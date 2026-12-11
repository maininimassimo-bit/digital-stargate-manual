from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median
import sys

NAMES = {
    "noise": ("BKL046-WFC3-GRW70-incertezza-v1", "182de4df0097ce682072072aa40be4b31c1a63c0e3e93026f870e5dbc0028104"),
    "paired": ("BKL046-WFC3-GRW70-CTE-paired-v1", "ce303d0b79905081f78541e3dbad1bf791cdd70c39ea65289edb73ade10beb8a"),
}
MODELS = ("errOnly", "medianMad", "medianSector")
SCALE = 2500


def frozen(path, record):
    data = (json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as output:
            output.write(data)
    return sha256(data).hexdigest()


def inputs(volume):
    result = {}
    for key, (folder, digest) in NAMES.items():
        content = (volume / folder / "riscontro.json").read_bytes()
        if sha256(content).hexdigest() != digest:
            raise ValueError(f"Input changed: {folder}")
        result[key] = json.loads(content)
    return result


def growth(f5, f10):
    if not 0 < f5 < f10:
        raise ValueError("Expected positive nested aperture flux")
    return SCALE * math.log10(f10 / f5)


def indexed(rows, identity):
    result = {}
    for row in rows:
        key = identity(row)
        if key in result:
            raise ValueError(f"Repeated observation or comparison: {key}")
        result[key] = row
    return result


def main():
    root, volume, target = map(Path, sys.argv[1:])
    protocol = frozen(root / "protocollo.json", {
        "schema": "BKL046_GRW70_NESTED_APERTURE_COLOR_V1",
        "axis": "FILTER_COLOR/2",
        "parents": NAMES,
        "metric": "Contrast at 5 px minus contrast at 10 px, recovered from per-filter log10(F10/F5)",
        "noise": "Use frozen FLC growth error with shared inner aperture covariance retained; quadrature for distinct frames only",
        "scope": "Fixed archived aperture sums. Empirical shell contribution includes background, centering, and detector response. FLT point estimates only."
    })
    data = inputs(volume)
    noise, paired = data["noise"], data["paired"]
    exposures = indexed(noise["exposures"], lambda row: row["file"])
    if set(exposures) != paired["exposures"].keys() or len(exposures) != 24:
        raise ValueError("Expected the same 24 exposures in both parents")
    by_visit = {}
    frames = []
    for filename, frame in sorted(exposures.items()):
        product = paired["exposures"][filename]
        key = (product["visit"], product["band"])
        if key in by_visit or product["state"] != "MEASURED" or frame["chip"] != product["chip"]:
            raise ValueError("Exposure or detector support mismatch")
        f5, f10 = (frame["flux"][k] for k in ("5", "10"))
        t5, t10 = (frame["flux"][k] * product["commonFlcToArchived"][k] * product["fltToFlc"][k]
                    for k in ("5", "10"))
        record = dict(file=filename, visit=key[0], band=key[1], chip=frame["chip"],
                      flcGrowthMmag=growth(f5, f10), fltGrowthMmag=growth(t5, t10),
                      flcShellFraction=(f10-f5)/f10, fltShellFraction=(t10-t5)/t10,
                      flcGrowthSigmaMmag={k: frame["estimates"][k]["growthSigmaMmag"] for k in MODELS})
        by_visit[key] = record
        frames.append(record)
    visits = indexed(noise["rows"], lambda r: (r["visit"], r["color"], r["radiusPx"]))

    def key(r):
        return (r["chip"], tuple(r["visits"]), r["color"], r["radiusPx"])

    native = indexed(noise["withinChipVisitComparisons"], key)
    alternate = indexed(paired["pairs"], key)
    if native.keys() != alternate.keys() or len(native) != 96:
        raise ValueError("Expected the same 96 radius-specific comparisons")
    results = []
    for chip, (a, b), color, radius in sorted(native):
        if radius != 5:
            continue
        first, second = color.split("-")
        a1, a2, b1, b2 = (by_visit[x, y] for x, y in ((a, first), (a, second), (b, first), (b, second)))
        four = (a1, a2, b1, b2)
        if any(row["chip"] != chip for row in four):
            raise ValueError("Chip mismatch")
        flc, flt = (a1[k] - a2[k] - b1[k] + b2[k] for k in ("flcGrowthMmag", "fltGrowthMmag"))
        delta = {r: visits[a, color, r]["officialResidualMmag"] - visits[b, color, r]["officialResidualMmag"]
                 for r in (5, 10)}
        product_effect = {r: alternate[chip, (a, b), color, r]["effectMmag"] for r in (5, 10)}
        if max(abs(flc - (delta[5] - delta[10])),
               abs(flt - (flc + product_effect[5] - product_effect[10]))) > 1e-8:
            raise ValueError("Nested growth disagrees with independent radius contrasts")
        errors = {m: math.hypot(*(r["flcGrowthSigmaMmag"][m] for r in four)) for m in MODELS}
        results.append(dict(chip=chip, visits=[a,b], color=color, flcMmag=flc, fltMmag=flt,
                            sigmaMmag=errors, flcOverSigma={m: abs(flc)/s for m,s in errors.items()},
                            flcResidual5Mmag=delta[5], flcResidual10Mmag=delta[10]))
    summary = dict(frames=len(frames), comparisons=len(results),
                   flcShellFractionRange=[min(r["flcShellFraction"] for r in frames),
                                          max(r["flcShellFraction"] for r in frames)],
                   medianAbsoluteFlcShellEffectMmag=median(abs(r["flcMmag"]) for r in results),
                   maxAbsoluteFlcShellEffectMmag=max(abs(r["flcMmag"]) for r in results),
                   maxAbsoluteFltMinusFlcMmag=max(abs(r["fltMmag"]-r["flcMmag"]) for r in results),
                   largest=max(results,key=lambda r:abs(r["flcMmag"])),
                   countFLCAbove3ByModel={m: sum(r["flcOverSigma"][m]>3 for r in results) for m in MODELS})
    digest = frozen(target, dict(protocolSha256=protocol, scientificClosures=0, nativeExecutions=0,
                                 summary=summary, frames=frames, comparisons=results))
    print(digest, json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
