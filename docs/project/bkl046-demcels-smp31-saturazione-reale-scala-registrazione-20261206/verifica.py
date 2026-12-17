"""Test stellar scale and registration on the real saturated SMP31 exposures."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).parent.parent
NATIVE = ROOT / "BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
SPATIAL = ROOT / "BKL046-DeMCELS-SMP31-recupero-residui-spaziali-20261206"
CONTROL = ROOT / "BKL046-DeMCELS-SMP31-controllo-590s-scala-registrazione-20261206"
NATIVE_CODE = "619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c"
SPATIAL_CODE = "c7b3240beb3dd49e0650aa86f6f8cf612dea4589611e799ba6bd682f71a204ef"
SPATIAL_REPORT = "0a20be95d647776ed590c8b53dcf6d67360721ef592c31a55a1502467b8bf3c3"
CONTROL_REPORT = "af71d046d36ef1665a6a29ce0a53771229d8d1dd42f0394069b736d65fff8af9"
MARKER = '            cases.append({"long":name,"independent30SecondTemplate":short,'
HOOK = """            observe(name, short, target, widened, aligned_sky, mask_core,
                    common_cov-targetwidth, proxy_value, proxy_valid & zero["valid"],
                    fit, wing["broaden"], g["kernel"], mask["project_template"], mask["SOURCE"])
"""
VARIANTS = ("narrowUnshifted", "narrowAligned", "wideUnshifted", "wideAligned")
METRICS = ("signedFluxDifference", "summedAbsolutePixelDifference", "centroidOffsetMagnitudeArcsec")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return value


def scope(path, source):
    context = {"__name__": "pinned_code", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), context)
    return context


def summarize(rows, metric):
    values = [r[metric] for r in rows]
    return dict(minimum=min(values), median=float(np.median(values)), maximum=max(values))


def run():
    code = NATIVE / "verifica.py"
    source = checked(code, NATIVE_CODE).decode("utf-8")
    assert source.count(MARKER) == 1
    old = json.loads(checked(SPATIAL / "riscontro.json", SPATIAL_REPORT))
    control = json.loads(checked(CONTROL / "riscontro.json", CONTROL_REPORT))
    assert control["summary"]["commonPSF"]["2.5"]["contrasts"][
        "summedAbsolutePixelDifference"]["alignmentAtNarrowScale"]["negative"] == 43
    ancient = {(row["long"], row["short"]): row["radii"] for row in old["cases"]}
    program = SPATIAL / "verifica.py"
    measure = scope(program, checked(program, SPATIAL_CODE))["spatial"]
    native = scope(code, source.replace(MARKER, HOOK+MARKER))
    attempts = {}

    def observe(long, short, target, widened, aligned_sky, mask_core, covariance,
                proxy, fixed_support, fit, broaden, kernel, project, point):
        key = long, short
        assert key not in attempts
        narrow, wide = [p["scale"] for p in fit["photometry"]]
        raw, aligned = (project(target | {"sky": sky}, widened)
                        for sky in (target["sky"], aligned_sky))
        variants = dict(zip(VARIANTS, ((raw, narrow), (aligned, narrow),
                                       (raw, wide), (aligned, wide)), strict=True))
        restored = {}
        for variant, ((prediction, available), scale) in variants.items():
            fill = mask_core & available
            valid = target["valid"] | fill
            image = np.where(target["valid"], target["intensity"], np.where(fill, prediction * scale, 0))
            restored[variant], _ = broaden(target | {"valid": valid, "intensity": image}, covariance,
                                           kernel, point)
        common = fixed_support.copy()
        for computed in restored.values():
            common &= computed["valid"]
        reference = ancient[key]
        spatial = {v: measure(target, x["intensity"], proxy, common, point) for v, x in restored.items()}
        for i, row in enumerate(spatial["narrowAligned"]):
            assert all(abs(row[q] - reference[i][q]) < 1e-12 for q in METRICS + ("supportFraction",))
        attempts[key] = dict(
            long=long, short=short, templateScales=[narrow, wide],
            templateShiftEastNorthArcsec=fit["shiftEastNorthArcsec"],
            byVariant=spatial,
        )

    native["observe"] = observe
    native["run"]()
    assert attempts.keys() == ancient.keys() and len(attempts) == 17
    cases = [attempts[k] for k in sorted(attempts)]
    summary = {}
    for i, radius in enumerate((1.5, 2.5, 3.5)):
        reductions = {v: [c["byVariant"][v][i] for c in cases] for v in VARIANTS}
        relative = {}
        for variant in VARIANTS:
            rows = reductions[variant]
            base = reductions["narrowAligned"]
            relative[variant] = dict(
                cases=len(rows),
                integratedPass=sum(abs(r["signedFluxDifference"]) <= .05 for r in rows),
                spatialPass=sum(r["summedAbsolutePixelDifference"] <= .05 for r in rows),
                distribution={m: summarize(rows, m) for m in METRICS},
                comparisonAgainstNarrowAligned={
                    m: dict(lower=sum(r[m] < b[m] for r,b in zip(rows,base,strict=True)),
                            medianDelta=float(np.median([r[m]-b[m] for r,b in zip(rows,base,strict=True)])))
                    for m in METRICS},
                bothApertureAndEveryQuadrantPass=sum(
                    abs(r["signedFluxDifference"]) <= .05 and
                    max(abs(q["signedDifferenceRelativeToRegion"]) for q in r["quadrants"].values()) <= .05
                    for r in rows),
            )
        summary[str(radius)] = relative
    return dict(schema="BKL046_SMP31_REAL_SATURATION_SCALE_BY_REGISTRATION_V1",
                priorSpatialResultSha256=SPATIAL_REPORT, artificialMaskControlSha256=CONTROL_REPORT,
                reproducedNarrowAlignedApertures=51,
                eightSaturatedExposures=True, sameLongProxyAllVariants=True,
                referenceScaleAndReferenceRegistrationFixed=True,
                allowedTemplatePixelsDQ3Or4Only=True, sameExposureTruthAvailable=False,
                scientificClosure=False, summary=summary, cases=cases)


if __name__ == "__main__":
    result = run()
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")

