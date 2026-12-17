"""Separate stellar scale and alignment in the observed SMP31 missing-core control."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np


ROOT = Path(__file__).parent.parent
PREVIOUS = ROOT / "BKL046-DeMCELS-SMP31-controllo-590s-residui-spaziali-20261206"
SCRIPT_PIN = "9660ac5b8a9dd3cd06e30038db16868a39f18eb2861684b52fce068b021db7f8"
REPORT_PIN = "57a483c8af643b0972e06e29c4d38a2cf965b6b3888313617417ebb7ed8ed435"
VARIANTS = ("base", "shiftedNarrow", "wideUnshifted", "shiftedWide")
REPRODUCED = ("signedFluxDifference", "summedAbsolutePixelDifference")
CHOICES = '            choices = {"base": (narrow*raw, r_ok), "shiftedWide": (wide*aligned, a_ok)}'


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return value


def case_key(case):
    return case["short"], case["domain"], case["projected800SecondMask"]


def describe(values):
    return dict(minimum=min(values), median=float(np.median(values)), maximum=max(values),
                negative=sum(v < 0 for v in values), positive=sum(v > 0 for v in values))


def run():
    code = PREVIOUS / "verifica.py"
    context = {"__name__": "pinned_control", "__file__": str(code)}
    exec(compile(checked(code, SCRIPT_PIN), str(code), "exec"), context)
    prior = json.loads(checked(PREVIOUS / "riscontro.json", REPORT_PIN))

    controls, recovery, spatial = (context[k] for k in ("CONTROL", "RECOVERY", "SPATIAL"))
    ns = context["namespace"]
    control_code = controls / "verifica.py"
    source = checked(control_code, context["CONTROL_CODE"]).decode("utf-8")
    assert source.count(context["CUT"]) == source.count(CHOICES) == 1
    additions = '\n            choices["shiftedNarrow"] = (narrow*aligned, a_ok)\n'
    additions += '            choices["wideUnshifted"] = (wide*raw, r_ok)'
    hook = "                observe((name, domain, mid), target, choices, flag)\n"
    modified = source.replace(CHOICES, CHOICES + additions).replace(context["CUT"], hook+context["CUT"])
    control = ns(control_code, modified)
    rcode, scode = recovery / "verifica.py", spatial / "verifica.py"
    pins = ns(rcode, checked(rcode, context["RECOVERY_CODE"]))
    measure = ns(scode, checked(scode, context["SPATIAL_CODE"]))["spatial"]
    center = pins["program"]("mask")["SOURCE"]
    observations = {}

    def observe(identity, target, variants, flags):
        assert identity not in observations
        missing = np.isin(flags, (3, 4))
        known = target["valid"] & ~missing & (flags >= 0)
        truth = target["intensity"]
        per_variant = {}
        for variant in VARIANTS:
            predicted, available = variants[variant]
            fill = target["valid"] & missing & available
            recovered = np.where(known, truth, np.where(fill, predicted, 0))
            per_variant[variant] = measure(target, recovered, truth, known | fill, center)
        observations[identity] = per_variant

    control["observe"] = observe
    inputs = [pins["read"](name)[0] for name in
              ("catalog", "photometry", "psf", "mask", "gaussian", "calibrationCode",
               "calibration", "wing", "align")]
    with TemporaryDirectory(prefix="dsg-smp31-factorial-") as work:
        computed = Path(work) / "photometry.json"
        control["main"](pins["DETECTORS"], *inputs, computed)
        fits = json.loads(computed.read_bytes())["stellarCalibration"]

    reference = {case_key(c): c["variants"] for c in prior["cases"]}
    assert len(reference) == 96 and reference.keys() == observations.keys()
    cases, replicated = [], 0
    for (short, domain, mask), values in sorted(observations.items()):
        diagonal = reference[(short, domain, mask)]
        apertures = []
        for index, aperture in enumerate((1.5, 2.5, 3.5)):
            radii = {v: values[v][index] for v in VARIANTS}
            assert all(row["radiusArcsec"] == aperture for row in radii.values())
            for variant in ("base", "shiftedWide"):
                for metric in REPRODUCED:
                    assert abs(diagonal[variant][index][metric] - radii[variant][metric]) < 1e-12
                    replicated += 1
            q = {v: max(abs(r["signedDifferenceRelativeToRegion"]) for r in row["quadrants"].values())
                 for v, row in radii.items()}
            apertures.append(dict(radiusArcsec=aperture, byVariant={
                v: {k: row[k] for k in REPRODUCED} | {"maximumAbsoluteQuadrantResidual": q[v]}
                for v, row in radii.items()}))
        cases.append(dict(short=short, domain=domain, projected800SecondMask=mask, apertures=apertures))
    assert replicated == 1152

    contrasts = {
        "scaleWideMinusNarrowWithoutAlignment": ("wideUnshifted", "base"),
        "scaleWideMinusNarrowWithAlignment": ("shiftedWide", "shiftedNarrow"),
        "alignmentAtNarrowScale": ("shiftedNarrow", "base"),
        "alignmentAtWideScale": ("shiftedWide", "wideUnshifted"),
    }
    summary = {}
    for domain in ("native", "commonPSF"):
        selected = [c["apertures"] for c in cases if c["domain"] == domain]
        summary[domain] = {}
        for i, ap in enumerate((1.5, 2.5, 3.5)):
            rows = [s[i]["byVariant"] for s in selected]
            metrics = {m: {k: describe([r[b][m] - r[a][m] for r in rows]) for k,(b,a) in contrasts.items()}
                       for m in REPRODUCED}
            for m in REPRODUCED:
                metrics[m]["interaction"] = describe([
                    (r["shiftedWide"][m] - r["wideUnshifted"][m]) -
                    (r["shiftedNarrow"][m] - r["base"][m]) for r in rows
                ])
            variants = {v: dict(
                integratedWithinFivePercent=sum(abs(r[v]["signedFluxDifference"]) <= .05 for r in rows),
                absoluteWithinFivePercent=sum(r[v]["summedAbsolutePixelDifference"] <= .05 for r in rows),
                integratedRange=describe([r[v]["signedFluxDifference"] for r in rows]),
                spatialRange=describe([r[v]["summedAbsolutePixelDifference"] for r in rows]),
            ) for v in VARIANTS}
            summary[domain][str(ap)] = dict(cases=len(rows), contrasts=metrics, variants=variants)
    scales = {s: dict(scales=[p["scale"] for p in fit["photometry"]],
                      shiftEastNorthArcsec=fit["shiftEastNorthArcsec"]) for s, fit in fits.items()}
    return dict(schema="BKL046_SMP31_590S_CONTROL_SCALE_BY_REGISTRATION_V1",
                previousReportSha256=REPORT_PIN, priorSpatialReductionsReproduced=replicated,
                independentLongControlFrames=1, referencesFittedOnNebularFlux=False,
                beyondObservedMaskFamilyQualified=False, scientificClosure=False,
                scalesAndOffsets=scales, summary=summary, cases=cases)


if __name__ == "__main__":
    result = run()
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")

