import hashlib
import json
import sys
from pathlib import Path

here = Path(__file__).parent
plan_bytes = (here / "protocollo.json").read_bytes()
settings = json.loads(plan_bytes)
PINNED_NAMES = ("misura.py", "protocollo.json", "acquisizione.json", "riscontro.json")
SAMPLING = """    ref, tgt = src[iy,ix],dst[ty,tx]
    valid &= (srcdq[iy,ix]==0)&(dstdq[ty,tx]==0)&np.isfinite(ref)&np.isfinite(tgt)"""
REPLACEMENT = """    ref, tgt, valid = sample_reference(src, srcdq, dst, dstdq, rx, ry, ix, iy, tx, ty, valid)"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sampler(np, bilinear):
    def sample(src, srcdq, dst, dstdq, rx, ry, ix, iy, tx, ty, valid):
        safe_x = np.where(valid, rx, 0)
        safe_y = np.where(valid, ry, 0)
        x0 = np.floor(safe_x).astype(int)
        y0 = np.floor(safe_y).astype(int)
        target = dst[ty, tx]
        valid = valid & (dstdq[ty, tx] == 0) & np.isfinite(target)
        pixels = []
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            pixel = src[y0 + dy, x0 + dx]
            valid &= (srcdq[y0 + dy, x0 + dx] == 0) & np.isfinite(pixel)
            pixels.append(pixel)
        if bilinear:
            u, v = safe_x - x0, safe_y - y0
            reference = (
                (1 - u) * (1 - v) * pixels[0] + u * (1 - v) * pixels[1]
                + (1 - u) * v * pixels[2] + u * v * pixels[3]
            )
        else:
            reference = src[iy, ix]
        return reference, target, valid
    return sample


def estimator_for(source, context, sample=None):
    if sample is not None:
        if source.count(SAMPLING) != 1:
            raise ValueError("Punto di ricampionamento ambiguo")
        source = source.replace(SAMPLING, REPLACEMENT)
    scope = {key: context[key] for key in ("np", "plan", "frames")}
    scope["sample_reference"] = sample
    exec(compile(source, "verified-v510-estimator.py", "exec"), scope)
    return scope["transfer"]


def support(row):
    return {name: {key: cell[key] for key in ("targetBlocks", "referenceCenterOverlap", "pairedBlocks")}
            for name, cell in row["held"].items()}


def ratio(row):
    held = row["held"]
    return held["0-64"]["p95AbsoluteFraction"] / held["center"]["p95AbsoluteFraction"]


def compare(folder, pins):
    inputs = {}
    for name, pin in zip(PINNED_NAMES, pins, strict=True):
        data = (folder / name).read_bytes()
        if digest(data) != pin:
            raise ValueError(f"Pin difforme: {folder.name}/{name}")
        inputs[name] = data
    loader = inputs["misura.py"].decode("utf-8")
    end = loader.index('source=code.decode("utf-8")')
    argv = sys.argv
    try:
        sys.argv = [str(folder / "misura.py"), pins[2], "unused"]
        context = {"__file__": sys.argv[0]}
        exec(compile(loader[:end], "verified-loader.py", "exec"), context)
    finally:
        sys.argv = argv
    code = context["code"].decode("utf-8")
    estimator = code[code.index("side=plan["):code.index("\nrows=[row for ref,tgt")]
    np = context["np"]
    baseline = estimator_for(estimator, context)
    nearest = estimator_for(estimator, context, sampler(np, bilinear=False))
    bilinear = estimator_for(estimator, context, sampler(np, bilinear=True))
    prior = json.loads(inputs["riscontro.json"])
    history = {(row["reference"], row["target"], row["fitHalf"]): row for row in prior["cases"]}
    cases = []
    for pair in context["pairs"]:
        ref, target = pair["referenceVisit"], pair["targetVisit"]
        for old, near, linear in zip(baseline(ref, target), nearest(ref, target), bilinear(ref, target), strict=True):
            fit = old["fitHalf"]
            historic = history.pop((ref, target, fit))
            for band, cell in old["held"].items():
                if cell != {key: val for key, val in historic["held"][band].items() if key != "relativeToCenter"}:
                    raise ValueError("Baseline difforme")
            if near["fitHalf"] != fit or linear["fitHalf"] != fit or support(near) != support(linear):
                raise ValueError("Supporto comune difforme")
            if near["trainEligible"] != linear["trainEligible"]:
                raise ValueError("Supporto di fit difforme")
            a, b = ratio(near), ratio(linear)
            cases.append({"proposal": pair["proposal"], "reference": ref, "target": target, "fitHalf": fit,
                          "baselineRatio": ratio(old), "commonNearestRatio": a, "commonBilinearRatio": b,
                          "edgeBlocksOriginal": old["held"]["0-64"]["pairedBlocks"],
                          "edgeBlocksCommon": near["held"]["0-64"]["pairedBlocks"],
                          "difference": b - a, "signChanged": (a > 1) != (b > 1)})
    if history:
        raise ValueError("Baseline non interamente verificata")
    return cases


results = [row for folder, pins in settings["datasets"].items()
           for row in compare(here.parent / folder, pins)]
print(json.dumps({"schema": settings["schema"], "protocolSha256": digest(plan_bytes),
                  "cases": results, "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True))
