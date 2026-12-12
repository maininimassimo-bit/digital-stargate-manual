"""Count exposure and timing-window terms directly from two pinned review rosters."""
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys

PATHS_AND_PINS = (
    ("BKL051-F06-roster-candidato-controbilanciato-20261205/sequenza-240-pose-candidata-per-revisione.csv",
     "ad171d0205e0845941adfa05ee8025762de5e27f69751519578d45ba8520791b"),
    ("BKL051-F06-quartetto-con-riconnessione-preservata-20261205/candidata.csv",
     "19de610a4a0ce8e9e785bf09089d729a62102e01b19f7b4381fc18451f688fbb"),
)


def get_rows(root, relative, pin):
    raw = (root / relative).read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs for {relative}")
    return list(csv.DictReader(StringIO(raw.decode("utf-8"))))


def count(rows, session, extended):
    rows = [row for row in rows if int(row["session"]) == session]
    keys = ("reviewOrder",) if extended else ("blockSequence", "frame")
    rows.sort(key=lambda row: tuple(int(row[key]) for key in keys))
    exposures = Counter(row["durationLabel"] for row in rows)
    gaps = Counter(row["gapLabel"] for row in rows if row["gapLabel"])
    if set(exposures) != {"D1", "D2"} or set(gaps) != {"short", "long", "connection"}:
        raise ValueError("Unexpected timing labels")
    if any(row["gapLabel"] and row["frame"] != "1" for row in rows):
        raise ValueError("Unexpected timed boundary")
    return exposures | gaps, len(rows) - 1 - sum(gaps.values())


def main():
    root, output = map(Path, sys.argv[1:])
    baseline, candidate = [get_rows(root, *item) for item in PATHS_AND_PINS]
    sessions = []
    for session in (1, 2):
        before, other_before = count(baseline, session, False)
        after, other_after = count(candidate, session, True)
        terms = {key: after[key] - before[key] for key in before}
        other = other_after - other_before
        if terms != {"D1": 12, "D2": 12, "short": 2, "long": 2, "connection": 0} or other != 20:
            raise ValueError("Unexpected supplemental timing envelope")
        sessions.append({"session": session, "baselineTerms": dict(before), "extendedTerms": dict(after),
                         "additionalTerms": terms, "additionalGapsWithoutTimedLabel": other})
    evidence = {"sessions": sessions, "scope": "review design only", "measuredWallTime": False,
                "admissionRequested": False, "inputSha256": [item[1] for item in PATHS_AND_PINS]}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(evidence, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()