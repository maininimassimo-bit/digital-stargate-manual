"""Measure the support effect of adding pose four to the A826 detector comparison."""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from statistics import median

THREE_SHA = "5bfcfe4ebe16e54efa86b75b54aedd57b1c34dc1bcfc1fdd55b9558f3634f653"
PAIRS = tuple(combinations(range(3), 2))
AXES = tuple(f"pose{i}MinusSky" for i in range(1, 4)) + tuple(
    f"pose{b+1}MinusPose{a+1}" for a, b in PAIRS
)

def read_json(path, expected=None):
    raw = path.read_bytes()
    actual = sha256(raw).hexdigest()
    if expected is not None and actual != expected:
        raise ValueError(f"{path.name}: report hash differs")
    return json.loads(raw), actual

def rows(report, offset, ifu):
    samples = report["common"]["measurement"]["centreOffsetsA"][offset]["slices"]
    result = {}
    for sample in samples:
        key = ifu, sample["slice"]
        if key in result or min(sample["bandCountsBlueCoreRed"]) < 8:
            raise ValueError(f"IFU {ifu}: duplicate slice or insufficient support")
        values = sample["posesMinusSky"][:3]
        result[key] = values + [values[b] - values[a] for a, b in PAIRS]
    return result

def decompose(before, after):
    shared = sorted(after)
    if not shared or set(after) - set(before):
        raise ValueError("Invalid nested slice support")
    contrasts = {}
    for i, axis in enumerate(AXES):
        initial = median(row[i] for row in before.values())
        common_initial = median(before[key][i] for key in shared)
        final = median(after[key][i] for key in shared)
        contrasts[axis] = {
            "initialMedian": initial, "finalMedian": final,
            "sliceSelectionShift": common_initial - initial,
            "matchedPixelSupportShift": final - common_initial,
            "medianOfPerSliceShifts": median(after[key][i] - before[key][i] for key in shared),
        }
    return contrasts

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("four_pose_rollup", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    four = args.four_pose_rollup.parent
    three = four.parent / "BKL046-30Dor-A826-OH-tre-pose-20261205"
    prior, _ = read_json(three / "riscontro.json", THREE_SHA)
    latest, latest_hash = read_json(args.four_pose_rollup)
    ifus = latest["ifus"]
    if (
        not ifus or not set(ifus) <= set(prior["ifus"]) or len(set(ifus)) != len(ifus)
        or latest["orderedPoses"] != [1, 2, 3, 4]
        or latest["completeIfuCoverage"] != (len(ifus) == 24)
        or latest["threePoseRollupSha256"] != THREE_SHA
    ):
        raise ValueError("Unexpected rollup scope")
    offsets = ("-8", "0", "8")
    before = {offset: {} for offset in offsets}
    after = {offset: {} for offset in offsets}
    for ifu in ifus:
        name = f"IFU-{ifu:02}.json"
        old, _ = read_json(three / "ifu" / name, prior["reportSha256"][name])
        new, _ = read_json(four / "ifu" / name, latest["reportSha256"][name])
        if old["ifu"] != ifu or new["ifu"] != ifu or old["sky"] != new["sky"]:
            raise ValueError(f"{name}: mismatched scope")
        for offset in offsets:
            before[offset].update(rows(old, offset, ifu))
            after[offset].update(rows(new, offset, ifu))
    result = {}
    for offset in offsets:
        contrasts = decompose(before[offset], after[offset])
        for axis, values in contrasts.items():
            published = latest["byOffsetAngstrom"][offset][axis]["pooledSlices"]["median"]
            if values["finalMedian"] != published:
                raise ValueError("Four-pose median differs")
            if len(ifus) == 24 and values["initialMedian"] != prior["byOffsetAngstrom"][offset][axis]["pooledSlices"]["median"]:
                raise ValueError("Three-pose median differs")
        result[offset] = {
            "initialSlices": len(before[offset]), "finalSlices": len(after[offset]),
            "contrasts": contrasts,
        }
    report = {
        "schema": "BKL046_A826_OH_FOUR_POSE_SUPPORT_V1",
        "ifus": ifus, "completeIfuCoverage": len(ifus) == 24,
        "threePoseSha256": THREE_SHA, "fourPoseSha256": latest_hash,
        "physicalSkyModelVerified": False, "result": result,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")

if __name__ == "__main__":
    main()
