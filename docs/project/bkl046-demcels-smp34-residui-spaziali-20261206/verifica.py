"""Repeat the frozen four spatial recovery variants on independent SMP34 images."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np


ROOT = Path(__file__).parent.parent
SMP34 = ROOT / "BKL046-DeMCELS-SMP34-controllo-recupero-20261206"
RECOVERY = ROOT / "BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
SPATIAL = ROOT / "BKL046-DeMCELS-SMP31-recupero-residui-spaziali-20261206"
CONTROL = ROOT / "BKL046-DeMCELS-SMP31-controllo-590s-scala-registrazione-20261206"
PINS = {
    "smp34Code": "ad149a29eea1ac1183c5ecf8537ab17f15327a06a356d1a5e1e1b9ce301429bc",
    "smp34Report": "a0f058c96f53c0d7d83ee30ce5ca8a4aecb709061fcf275c045ccfcb997b8eed",
    "recoveryCode": "619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c",
    "spatialCode": "c7b3240beb3dd49e0650aa86f6f8cf612dea4589611e799ba6bd682f71a204ef",
    "smp31Control": "af71d046d36ef1665a6a29ce0a53771229d8d1dd42f0394069b736d65fff8af9",
}
CHOICES = '                choices = {"base": (narrow*raw, v0), "shiftedWide": (wide*shift, v1)}'
MARKER = '                    cases.append({"target": "LMC-SMP-34", "long":dst, "short":src, "domain":tag, "mask":mid,'
VARIANTS = ("base", "shiftedNarrow", "wideUnshifted", "shiftedWide")


def checked(path, key):
    value = path.read_bytes()
    if sha256(value).hexdigest() != PINS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return value


def scope(path, source):
    context = {"__name__": "pinned_code", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), context)
    return context


def identity(row):
    return row["long"], row["short"], row["domain"], row["mask"]


def run():
    code = SMP34 / "verifica-016.py"
    source = checked(code, "smp34Code").decode("utf-8")
    oracle = json.loads(checked(SMP34 / "riscontro-016.json", "smp34Report"))
    smp31 = json.loads(checked(CONTROL / "riscontro.json", "smp31Control"))
    assert smp31["summary"]["commonPSF"]["2.5"]["contrasts"][
        "summedAbsolutePixelDifference"]["alignmentAtNarrowScale"]["negative"] == 43
    assert source.count(CHOICES) == source.count(MARKER) == 1
    additions = '\n                choices["shiftedNarrow"] = (narrow*shift, v1)\n'
    additions += '                choices["wideUnshifted"] = (wide*raw, v0)'
    hook = "                    observe((dst, src, tag, mid), target, choices, flag, source)\n"
    actual = scope(code, source.replace(CHOICES, CHOICES+additions).replace(MARKER, hook+MARKER))
    recovery = RECOVERY / "verifica.py"
    spatial = SPATIAL / "verifica.py"
    core = scope(recovery, checked(recovery, "recoveryCode"))
    metric = scope(spatial, checked(spatial, "spatialCode"))["spatial"]
    saved = {}

    def observe(identity, target, choices, flag, center):
        assert identity not in saved
        missing = np.isin(flag, (3, 4))
        known = target["valid"] & ~missing & (flag >= 0)
        truth = target["intensity"]
        reductions = {}
        for variant in VARIANTS:
            predicted, available = choices[variant]
            fill = target["valid"] & missing & available
            restored = np.where(known, truth, np.where(fill, predicted, 0))
            reductions[variant] = metric(target, restored, truth, known | fill, center)
        saved[identity] = reductions

    actual["observe"] = observe
    inputs = [core["read"](name)[0] for name in ("photometry", "psf", "mask", "gaussian", "wing", "align", "control")]
    with TemporaryDirectory(prefix="dsg-smp34-spatial-") as work:
        result = Path(work) / "photometry.json"
        actual["main"](ROOT / "BKL046-DeMCELS-nebulose-controlli-saturazione-20261206", core["DETECTORS"],
                       ROOT / "BKL046-DeMCELS-SMP34-SMP71-fotometria-N662-20261206/riscontro-ampliato.json",
                       SMP34 / "gaia-016.csv", ROOT / "BKL046-DeMCELS-SMP34-SMP71-fotometria-N662-20261206/misura-ampliata.py", *inputs, result)
        redo = json.loads(result.read_bytes())

    previous = {identity(c): c for c in oracle["cases"]}
    rerun = {identity(c): c for c in redo["cases"]}
    assert len(previous) == 128 and previous.keys() == rerun.keys() == saved.keys()
    assert len(redo["omittedPairs"]) == 7
    pairs, checks = [], 0
    for key, values in sorted(saved.items()):
        for v in ("base", "shiftedWide"):
            for r, old, new in zip(values[v], previous[key]["measurements"], rerun[key]["measurements"], strict=True):
                assert r["radiusArcsec"] == old["radiusArcsec"] == new["radiusArcsec"]
                source_error = old["models"][v]["fractionalError"]
                assert abs(source_error - r["signedFluxDifference"]) < 1e-12
                assert abs(source_error - new["models"][v]["fractionalError"]) < 1e-12
                checks += 1
        long, short, domain, mask = key
        pairs.append(dict(long=long, short=short, domain=domain, projectedSMP31Mask=mask, byVariant=values))
    assert checks == 768 and len({c["long"] for c in pairs}) == 5

    summary = {}
    for domain in ("native", "commonPSF"):
        selected = [c["byVariant"] for c in pairs if c["domain"] == domain]
        summary[domain] = {}
        for i, ap in enumerate((1.5, 2.5, 3.5)):
            summary[domain][str(ap)] = {}
            base = [c["base"][i] for c in selected]
            for v in VARIANTS:
                rows = [c[v][i] for c in selected]
                integrated = [r for r in rows if abs(r["signedFluxDifference"]) <= .05]
                delta = [r["summedAbsolutePixelDifference"] - b["summedAbsolutePixelDifference"]
                         for r, b in zip(rows, base, strict=True)]
                summary[domain][str(ap)][v] = dict(
                    cases=len(rows), integratedWithinFivePercent=len(integrated),
                    bothIntegratedAndAbsoluteWithinFivePercent=sum(
                        r["summedAbsolutePixelDifference"] <= .05 for r in integrated),
                    integratedAndAllQuadrantsWithinFivePercent=sum(
                        max(abs(q["signedDifferenceRelativeToRegion"]) for q in r["quadrants"].values()) <= .05
                        for r in integrated),
                    medianAbsoluteResidual=float(np.median([r["summedAbsolutePixelDifference"] for r in rows])),
                    absoluteResidualLowerThanNarrowUnshifted=sum(d < 0 for d in delta),
                    medianAbsoluteResidualChangeAgainstNarrowUnshifted=float(np.median(delta)),
                )
    return dict(schema="BKL046_SMP34_INDEPENDENT_NEBULA_SPATIAL_RECOVERY_FACTORIAL_V1",
                inputs=PINS, measuredLongFrames=5, matchedExposurePairs=8, projectedMasks=8,
                artificialHidingOfOriginallyMeasuredPixels=True, trueSaturationRecoveryVerified=False,
                reproducedPriorIntegratedMeasurements=checks, scientificClosure=False,
                omittedPairs=redo["omittedPairs"], summary=summary, cases=pairs)


if __name__ == "__main__":
    result = run()
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")

