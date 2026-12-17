"""Replay Orion's measured residuals after substituting archived calibration maps."""
from hashlib import sha256
from io import BytesIO
from itertools import product
from pathlib import Path
import json
import sys


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "b81022b7303fc80fb275bc79ec0029675138a30603846d109778c7e5b8e44dec"
plan = json.loads(verified(root / "protocollo.json", authority))
archive, transfer, cygnus, runtime, output = map(Path, sys.argv[1:])
driver = transfer / "trasferisci.py"
source = verified(driver, plan["transferEngineSha256"]).decode("utf-8")
prior = json.loads(verified(transfer / "riscontro.json", plan["transferReceiptSha256"]))
env = {"__file__": str(driver)}
original_argv = sys.argv
try:
    sys.argv = [str(driver), str(archive / "BKL046-MARS-ZTF-notti-indipendenti-20261206"),
                str(cygnus), str(runtime), str(output)]
    exec(compile(source[:source.index("\nmeasured = []")], str(driver), "exec"), env)
finally:
    sys.argv = original_argv

np, fits, tools = env["np"], env["fits"], env["tools"]
field = next(f for f in env["plan"]["fields"] if f["name"] == plan["field"])
tools["plan"]["pairs"] = field["pairs"]
nights = [night for pair in field["pairs"] for night in pair]
images, origins = env["visits"](field)
science = {m["referenceId"]: m["sha256"] for m in env["manifest"]["inputs"] if m["role"] == "science"}
threshold = plan["minimumDqFraction"]
original = tools["detector_cells"](images)
baseline = tools["cohort"](original, threshold)
if baseline != next(f["primary"] for f in prior["transfer"] if f["field"] == field["name"]):
    raise ValueError("Archived Orion primary replay differs")
basis = original[original[:, 2] >= threshold]
xy, levels = basis[:, :2], basis[:, 3:]


def calibration(directory, manifest_name, digest):
    base = archive / directory
    rows = json.loads(verified(base / manifest_name, digest))["calibrations"]
    index = {x["referenceId"]: x for x in rows if x["field"] == field["name"]}
    if list(sorted(index)) != list(sorted(nights)):
        raise ValueError("Mismatched calibration visits")
    maps, records = [], []
    for night in nights:
        row = index[night]
        if not row["fitsObservingRosterVerified"] or row["scienceSha256"] != science[night]:
            raise ValueError(f"Calibration science binding failed: {night}")
        data = verified(base / row["file"], row["sha256"])
        image = fits.getdata(BytesIO(data), memmap=False)
        if len(data) != row["bytes"] or list(image.shape) != row["geometry"]:
            raise ValueError(f"Calibration shape mismatch: {night}")
        maps.append(image)
        records.append({"id": row["calibrationId"], "night": night, "sha256": row["sha256"]})
    return maps, records


biases, bias_ids = calibration("BKL046-ZTF-Bias-CCD08Q1-20261207", "acquisizione-bias.json",
                               plan["biasManifestSha256"])
flats, flat_ids = calibration("BKL046-ZTF-Flat-CDD08Q1-20261207", "acquisizione-flat.json",
                              plan["flatManifestSha256"])
centered = xy - np.median(xy, axis=0)
plane = np.column_stack((np.ones(len(xy)), centered / 512))
zone = (centered[:, 0] >= 0).astype(int) + 2 * (centered[:, 1] >= 0).astype(int)
local = np.median(levels, axis=1)
local /= np.median(local)
designs = []
settings = tools["plan"]["design"]
wave = np.sin(np.sum(xy, axis=1) * (2 * np.pi / settings["periodPx"]))
for factors in settings["factors"]:
    designs.append(np.block([[wave[:, None], (wave * local * factors[0])[:, None], plane, np.zeros_like(plane)],
                             [wave[:, None], (wave * local * factors[1])[:, None], np.zeros_like(plane), plane]]))


def detrend(values):
    delta = values[:, [1, 3]] - values[:, [0, 2]]
    return delta - plane @ np.linalg.lstsq(plane, delta, rcond=None)[0]


def prediction(residual):
    scores = []
    for design in designs:
        sectors = []
        for i in range(4):
            test = np.tile(zone == i, 2)
            error = np.linalg.lstsq(design[~test], np.concatenate(residual.T)[~test], rcond=None)[0][:2]
            held = design[test, :2] @ error
            sectors.append([*map(float, error), float(np.sqrt(np.mean(held**2)))])
        scores.append(sectors)
    return np.array(scores)


def substitutes(bias_index, flat_index):
    changed = []
    for k, (x, y, x1, y1, s, q) in enumerate(images):
        crop = np.s_[y:y1, x:x1]
        b1, b2 = biases[k][crop], biases[bias_index][crop]
        f1, f2 = flats[k][crop], flats[flat_index][crop]
        good = np.isfinite(s) & (q == 0)
        valid = np.isfinite(b1) & np.isfinite(b2) & np.isfinite(f1) & np.isfinite(f2) & (f1 > 0) & (f2 > 0)
        if np.any(good & ~valid):
            raise ValueError(f"Calibration would change valid support: {nights[k]}")
        values = np.full(s.shape, np.nan, dtype=float)
        values[good] = (s[good].astype(float) * f1[good] + (b1[good] - b2[good]).astype(float)) / f2[good]
        changed.append((x, y, x1, y1, values, q))
    rows = tools["detector_cells"](changed)
    rows = rows[rows[:, 2] >= threshold]
    np.testing.assert_array_equal(rows[:, :3], basis[:, :3])
    return detrend(rows[:, 3:])


observed = detrend(levels)
baseline_scores = prediction(observed)
for i, case in enumerate(baseline["cases"]):
    for j, sector in enumerate(case["sectors"]):
        expected = [*sector["signedErrors"], sector["metrics"]["heldTrueComponentRmseDN"]["observedLayout"]]
        np.testing.assert_allclose(baseline_scores[i, j], expected, rtol=0, atol=1e-10)
p90 = np.percentile(np.abs(observed), 90, axis=0)
results = []
maps = {}
for b, f in product(range(4), repeat=2):
    residual = substitutes(b, f)
    maps[b, f] = residual
    scores = prediction(residual)
    changes = np.percentile(np.abs(residual - observed), 90, axis=0)
    results.append({"bias": bias_ids[b]["id"], "flat": flat_ids[f]["id"],
                    "p90ChangeDN": changes.tolist(), "fractionsOfObservedP90": (changes / p90).tolist(),
                    "scores": scores.tolist(), "maxAbsoluteScoreChange": np.max(abs(scores - baseline_scores), axis=(0, 1)).tolist(),
                    "sectorsWithImprovedHeldPrediction": np.flatnonzero(scores[1, :, 2] < scores[0, :, 2]).tolist()})
one_map = {}
for dim, name in enumerate(("bias", "flat")):
    changes = []
    for (a, first), (b, second) in product(maps.items(), repeat=2):
        if a < b and a[1-dim] == b[1-dim]:
            changes.append(np.percentile(abs(first - second), 90, axis=0))
    if len(changes) != 24:
        raise ValueError("Incomplete fixed-other map contrasts")
    one_map[name] = np.max(changes, axis=0).tolist()
report = {"schema": plan["schema"], "protocolSha256": authority, "cells": len(xy),
          "primaryReplayExact": True, "field": field["name"], "pairs": field["pairs"], "calibrations": {
              "bias": bias_ids, "flat": flat_ids}, "observedP90DN": p90.tolist(),
          "baselineScores": baseline_scores.tolist(), "p90MaxWhenOnlyOneMapChangesDN": one_map,
          "allSubstitutionsSmallAt10Percent": all(max(r["fractionsOfObservedP90"]) <= .1 for r in results),
          "substitutions": results, "nativeExecutions": 0, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n")

