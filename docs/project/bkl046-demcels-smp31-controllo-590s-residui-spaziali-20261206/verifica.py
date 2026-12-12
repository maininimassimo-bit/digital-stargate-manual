"""Measure SMP31 spatial recovery errors against a deliberately hidden, observed core."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np


ROOT = Path(__file__).parent.parent
CONTROL = ROOT / "BKL046-DeMCELS-SMP31-controllo-590s-20261206"
RECOVERY = ROOT / "BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
SPATIAL = ROOT / "BKL046-DeMCELS-SMP31-recupero-residui-spaziali-20261206"
CONTROL_CODE = "a11449d2b9f89b57c6c9e2e72f5ebd82e8a8b92409d08fe0cf0995fe7606a446"
CONTROL_RESULT = "9e5fb052bb6621ff3cafdc87957131b6732ce53f105bbb776a624789cbc67807"
RECOVERY_CODE = "619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c"
SPATIAL_CODE = "c7b3240beb3dd49e0650aa86f6f8cf612dea4589611e799ba6bd682f71a204ef"
SPATIAL_RESULT = "0a20be95d647776ed590c8b53dcf6d67360721ef592c31a55a1502467b8bf3c3"
CUT = "                cases.append({\"target\": CONTROL, \"reference\": name, \"domain\": domain,"


def read(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return value


def namespace(code, text):
    global_scope = {"__name__": "pinned_code", "__file__": str(code)}
    exec(compile(text, str(code), "exec"), global_scope)
    return global_scope


def key(case):
    return case["reference"], case["domain"], case["projectedMask"]


def run():
    code = CONTROL / "verifica.py"
    source = read(code, CONTROL_CODE).decode("utf-8")
    oracle = json.loads(read(CONTROL / "riscontro.json", CONTROL_RESULT))
    real_report = json.loads(read(SPATIAL / "riscontro.json", SPATIAL_RESULT))
    recovery = RECOVERY / "verifica.py"
    spatial = SPATIAL / "verifica.py"
    pins = namespace(recovery, read(recovery, RECOVERY_CODE))
    spatial_stats = namespace(spatial, read(spatial, SPATIAL_CODE))["spatial"]
    point = pins["program"]("mask")["SOURCE"]
    assert source.count(CUT) == 1
    hook = "                observe((name, domain, mid), target, choices, flag)\n"
    context = namespace(code, source.replace(CUT, hook + CUT))
    results = {}

    def observe(identity, target, variants, flags):
        if identity in results:
            raise ValueError("Duplicate control identity")
        missing = np.isin(flags, (3, 4))
        known = target["valid"] & ~missing & (flags >= 0)
        truth = target["intensity"]
        observations = {}
        for variant, (prediction, available) in variants.items():
            fill = target["valid"] & missing & available
            support = known | fill
            recovered = np.where(known, truth, np.where(fill, prediction, 0))
            observations[variant] = spatial_stats(target, recovered, truth, support, point)
        results[identity] = observations

    context["observe"] = observe
    inputs = [pins["read"](name)[0] for name in
              ("catalog", "photometry", "psf", "mask", "gaussian", "calibrationCode",
               "calibration", "wing", "align")]
    with TemporaryDirectory(prefix="dsg-smp31-spatial-control-") as work:
        native_report = Path(work) / "photometry.json"
        context["main"](pins["DETECTORS"], *inputs, native_report)
        recalculated = json.loads(native_report.read_bytes())

    previous = {key(case): case for case in oracle["cases"]}
    rerun = {key(case): case for case in recalculated["cases"]}
    assert len(previous) == 96 and previous.keys() == results.keys() == rerun.keys()
    cases, checks = [], 0
    for identity, variants in sorted(results.items()):
        for variant, radii in variants.items():
            for a, b, observed in zip(previous[identity]["measurements"], rerun[identity]["measurements"], radii, strict=True):
                assert a["radiusArcsec"] == b["radiusArcsec"] == observed["radiusArcsec"]
                error = a["models"][variant]["fractionalError"]
                assert abs(error - b["models"][variant]["fractionalError"]) < 1e-12
                assert abs(error - observed["signedFluxDifference"]) < 1e-12
                assert abs(observed["signedFluxDifference"] - observed["positiveResidualFlux"]
                           + observed["negativeResidualFluxMagnitude"]) < 1e-12
                checks += 1
        ref, domain, mask = identity
        cases.append(dict(short=ref, domain=domain, projected800SecondMask=mask, variants=variants))

    summary = {}
    for domain in ("native", "commonPSF"):
        summary[domain] = {}
        for variant in ("base", "shiftedWide"):
            summary[domain][variant] = {}
            for index, aperture in enumerate((1.5, 2.5, 3.5)):
                rows = [c["variants"][variant][index] for c in cases if c["domain"] == domain]
                within = [r for r in rows if abs(r["signedFluxDifference"]) <= .05]
                absolute = [r["summedAbsolutePixelDifference"] for r in rows]
                summary[domain][variant][str(aperture)] = dict(
                    cases=len(rows),
                    integratedWithinFivePercent=len(within),
                    withinWithAbsoluteResidualOverFivePercent=sum(
                        r["summedAbsolutePixelDifference"] > .05 for r in within),
                    withinWithAnyQuadrantOverFivePercent=sum(
                        max(abs(q["signedDifferenceRelativeToRegion"]) for q in r["quadrants"].values()) > .05
                        for r in within),
                    absoluteResidualRange=[min(absolute), max(absolute)],
                    realRecoverySeparateComparison=real_report["summary"][str(aperture)],
                )

    return dict(schema="BKL046_SMP31_MEASURED_590S_HIDDEN_CORE_SPATIAL_CONTROL_V1",
                observedControlSha256=CONTROL_RESULT, relatedRealRecoverySpatialSha256=SPATIAL_RESULT,
                comparativeDomainsDiffer=True, controlFrameCount=1, projectedPhysicalMaskCount=8,
                independent30SecondTemplateCount=6, maskAppliedAfterConvolutionInCommonPsfDomain=True,
                referencePixelsInMaskUsedForFit=False, summedAbsolutePixelDifferenceIsNoiseCorrected=False,
                integratedComparisonsReproduced=checks, scientificClosure=False, summary=summary, cases=cases)


if __name__ == "__main__":
    result = run()
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")

