"""Summarize the archived and replayed ACS DQ bit 4096 for both NGC288 visits."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def metrics(counts):
    archived, replayed, shared = counts
    require(all(type(c) is int for c in counts) and
            0 <= shared <= min(archived, replayed) and
            archived + replayed - shared <= 2048 * 4096,
            "Invalid ACS DQ counts")
    union = archived + replayed - shared
    return {
        "archived": archived, "replayed": replayed, "shared": shared,
        "archivedOnly": archived - shared, "replayedOnly": replayed - shared,
        "jaccard": shared / union if union else None,
    }


def summarize(root):
    params = json.loads((root / "parametri.json").read_bytes())
    receipts = json.loads((root / "esito-guest.json").read_bytes())
    require(receipts["guestExit"] == 0, "DrizzlePac guest failed")
    result = {}
    for visit, parameters in params["associations"].items():
        require(receipts["visits"].get(visit, {}).get("exit") == 0, visit)
        relative = Path("result") / visit / "esito-replay.json"
        data = (root / "export" / relative).read_bytes()
        seal = receipts["files"][relative.as_posix()]
        require(len(data) == seal["bytes"] and sha256(data).hexdigest() == seal["sha256"],
                f"Export does not match the receipt: {relative}")
        report = json.loads(data)
        require(report["association"] == visit, visit)
        require(set(report["files"]) == set(parameters["inputFiles"]), visit)
        chips = []
        for filename, exposure in sorted(report["files"].items()):
            require(sorted(c["chip"] for c in exposure["chips"]) == [1, 2], filename)
            for chip in exposure["chips"]:
                row = metrics([chip["archived"], chip["replayed"], chip["overlap"]])
                require(type(chip["otherBitsChanged"]) is int and
                        0 <= chip["otherBitsChanged"] <= 2048 * 4096, filename)
                chips.append(dict(row, exposure=filename, chip=chip["chip"],
                                  otherBitsChanged=chip["otherBitsChanged"]))
        positions = set()
        transitions = Counter()
        for sample in report["measures"]:
            identity = (sample["gaiaDR3"], sample["chip"], tuple(sample["xy"]))
            require(identity not in positions, f"Duplicate Gaia measurement: {identity}")
            positions.add(identity)
            states = tuple(bool(sample[key] & 4096) for key in ("archiveDQ", "replayDQ"))
            transitions[("flagged" if states[0] else "clear") + "To" +
                        ("Flagged" if states[1] else "Clear")] += 1
        require(len(positions) == 12 and len(chips) == 10, visit)
        totals = {key: sum(row[key] for row in chips)
                  for key in ("archived", "replayed", "shared", "archivedOnly",
                              "replayedOnly", "otherBitsChanged")}
        union = totals["archivedOnly"] + totals["replayedOnly"] + totals["shared"]
        totals["jaccard"] = totals["shared"] / union if union else None
        result[visit] = dict(pooled=totals, chips=chips, gaiaDQTransitions=transitions,
                             exportedMaskCount=receipts["visits"][visit]["masks"])
    return dict(visits=result, scope="ACS/WFC F606W, archived FLC inputs and WCS",
                historicalMaskBytesCompared=False, photometryQualified=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = summarize(args.root)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
