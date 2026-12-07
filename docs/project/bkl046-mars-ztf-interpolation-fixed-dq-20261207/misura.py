"""Compare subpixel interpolation on common MARS/ZTF DQ support."""
from hashlib import sha256
import json
from math import cos, floor, hypot, radians, sin
from pathlib import Path
import sys
import types

SOURCE = Path("U:/coordinatore-r4-bkl046/BKL046-MARS-ZTF-fotometria-sensibilita-registrazione-20261204/verifica.py")
SOURCE_SHA = "d94997615ea698ae989c5fcdac76281543ab778d93a5a79048bbff1427d5f74b"
DENSE_SHA = "308b25d4b6b4e019480d2122bfa9209885531cb5b9b59b3d1e18bb3b581633a4"
STEPS = (0.025, 0.100)
AXES = {0: (1, 0), 45: (1, 1), 90: (0, 1), 135: (-1, 1), 180: (-1, 0),
        225: (-1, -1), 270: (0, -1), 315: (1, -1)}
MODES = ("bilinear", "cubic")


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source: {path.name}")
    return raw


def shift_for(step, angle):
    if angle in AXES:
        dx, dy = AXES[angle]
        norm = hypot(dx, dy)
        return step * dx / norm, step * dy / norm
    return step * cos(radians(angle)), step * sin(radians(angle))


def cubic_weight(t):
    x = abs(t)
    if x < 1:
        return 1.5 * x**3 - 2.5 * x**2 + 1
    if x < 2:
        return -0.5 * x**3 + 2.5 * x**2 - 4 * x + 2
    return 0.0


def weights(t):
    start = floor(t)
    return [(sample, max(0.0, 1 - abs(t - sample)), cubic_weight(t - sample))
            for sample in range(start - 1, start + 3)]


def resample(image, dq, dx, dy, np):
    core = image[2:-2, 2:-2]
    h, w = core.shape
    bilinear = np.zeros_like(core)
    cubic = np.zeros_like(core)
    flags = np.zeros_like(dq[2:-2, 2:-2])
    for ix, bx, cx in weights(dx):
        for iy, by, cy in weights(dy):
            linear_weight, cubic_weight_value = bx * by, cx * cy
            if linear_weight or cubic_weight_value:
                patch = np.s_[2 + iy:2 + iy + h, 2 + ix:2 + ix + w]
                if linear_weight:
                    bilinear += image[patch] * linear_weight
                if cubic_weight_value:
                    cubic += image[patch] * cubic_weight_value
                flags |= dq[patch]
    return (bilinear, cubic), flags


def controls(np):
    image = np.arange(49, dtype=float).reshape(7, 7)
    dq = np.zeros_like(image, dtype=np.uint16)
    dq[3, 3] = 4
    identity, flags = resample(image, dq, 0.0, 0.0, np)
    if any(not np.array_equal(item, image[2:-2, 2:-2]) for item in identity) or not np.array_equal(
        flags, dq[2:-2, 2:-2]
    ):
        raise ValueError("Identity or support failed")
    offset, flags = resample(image, dq, 0.125, -0.25, np)
    expected = image[2:-2, 2:-2] + 0.125 - 7 * 0.25
    if any(not np.allclose(item, expected, rtol=0, atol=1e-12) for item in offset) or not np.all(flags == 4):
        raise ValueError("Linear ramp or cubic support failed")


def evaluate(field, meta, stars, matches, estimator, bank, angles):
    np = estimator.np
    sources = estimator.sources
    image, dq = (
        estimator.fits.getdata(sources.checked(sources.INPUTS / f"{field}-{ending}.fits", meta[role]["sha256"]),
                               memmap=False)
        for role, ending in (("science", "sci"), ("mask", "dq"))
    )
    by_id = {row["gaiaSource"]: row for row in matches}
    if len(by_id) != len(matches) or image.shape != dq.shape:
        raise ValueError("Invalid source geometry")
    pad = estimator.half + 2
    chips = []
    for star in stars:
        ref = by_id[star["gaiaSource"]]
        if (ref["sector"], ref["ztfSource"]) != (star["sector"], star["ztfSource"]):
            raise ValueError("Frozen cohort differs")
        x, y = ref["peak"]
        if not (pad <= x < image.shape[1] - pad and pad <= y < image.shape[0] - pad):
            raise ValueError("Interpolation footprint outside the image")
        sl = np.s_[y-pad:y+pad+1, x-pad:x+pad+1]
        chips.append((image[sl].astype(float), dq[sl]))

    results = {}
    for step, angle in [(0.0, 0), *((s, a) for s in STEPS for a in angles)]:
        dx, dy = shift_for(step, angle)
        values = {mode: [] for mode in MODES}
        rejected = {}
        for pixels, mask in chips:
            alternatives, flags = resample(pixels, mask, dx, dy, np)
            source, original_dq = pixels[2:-2, 2:-2], mask[2:-2, 2:-2]
            measured = {}
            refused = {}
            for mode, shifted in zip(MODES, alternatives, strict=True):
                try:
                    pair = estimator.measure.paired_apertures(
                        source, shifted * 1.02 + 25, original_dq, flags,
                        radii=estimator.radii, annulus=estimator.annulus, minimum=estimator.minimum,
                    )
                except estimator.measure.PairDomainError as exc:
                    refused[mode] = str(exc)
                else:
                    measured[mode] = [(pair["flux"][str(r)]["fractionalChange"] - .02) * 100
                                      for r in estimator.radii]
            if refused:
                if set(refused) != set(MODES) or len(set(refused.values())) != 1:
                    raise ValueError("Clipping or support differs when using the same DQ")
                reason = refused["bilinear"]
                rejected[reason] = rejected.get(reason, 0) + 1
            else:
                for mode in MODES:
                    values[mode].append(measured[mode])
        count = len(values["cubic"])
        if step == 0 and (count != {"Orion": 224, "M20": 307}[field]
                          or any(np.abs(values[m]).max() > 5e-12 for m in MODES)):
            raise ValueError("Zero-displacement fixture regression")
        difference = np.asarray(values["cubic"]) - np.asarray(values["bilinear"])
        if count + sum(rejected.values()) != len(chips):
            raise ValueError("Incomplete accounting")
        results[f"{step}/{angle}"] = dict(accepted=count, rejected=rejected,
            bilinear=bank.metrics(values["bilinear"], estimator.radii, np),
            cubic=bank.metrics(values["cubic"], estimator.radii, np),
            pairedCubicMinusBilinear=bank.metrics(difference, estimator.radii, np))
    return results


def main(dense_path, output):
    dense = json.loads(pinned(dense_path, DENSE_SHA))
    if not dense["originalEightDirectionReplayExact"] or dense["nativeExecutions"]:
        raise ValueError("Unexpected dense source scope")
    bank = types.ModuleType("frozen_bank")
    bank.__file__ = str(SOURCE)
    exec(compile(pinned(SOURCE, SOURCE_SHA), str(SOURCE), "exec"), bank.__dict__)
    estimator = bank.load()
    controls(estimator.np)
    meta, original, matches = estimator.preflight()
    fields = {}
    for field in ("Orion", "M20"):
        angles = sorted({*AXES, 247.5, 303.75})
        results = evaluate(field, meta[field], original["results"][field]["records"],
                           matches[field]["records"], estimator, bank, angles)
        summaries = {}
        for step in STEPS:
            group = [results[f"{step}/{a}"] for a in angles]
            summaries[str(step)] = dict(
                includedAngleDegrees=angles,
                sameSupportCountRange=[min(row["accepted"] for row in group), max(row["accepted"] for row in group)],
                maximumP90ByAperture={
                    str(r): {mode: max(row[mode][str(r)]["p90AbsolutePp"] for row in group)
                             for mode in ("bilinear", "cubic", "pairedCubicMinusBilinear")}
                    for r in estimator.radii
                },
            )
        fields[field] = dict(summary=summaries, results=results)
    result = dict(schema="BKL046_ZTF_INTERPOLATION_FIXED_DQ_V1", fields=fields,
                  sources=dict(frozenEstimator=SOURCE_SHA, denseGrid=DENSE_SHA),
                  interpolation="Bilinear and separable Keys cubic a=-0.5 over shared union of nonzero contributing DQ",
                  testRampAndIdentityPassed=True, scientificClosures=0, nativeExecutions=0)
    raw = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
