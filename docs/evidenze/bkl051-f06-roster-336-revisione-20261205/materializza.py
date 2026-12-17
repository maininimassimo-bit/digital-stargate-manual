from argparse import ArgumentParser
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path


PINS = {
    "BKL051-F06-ordine-minimax-esclusioni-20261205/candidata-a.csv":
        "a3bec284926083db7d0b52701453a8d70dec2a51132e95ef7ec8afb39d61ba7e",
    "BKL051-F06-estensione-controbilanciata-336-20261205/riscontro-a.json":
        "9809b5c93d9fef2617297b08a77dac415b0fdbe55339b99674aaab1e7c2a49c8",
}
FIELDS = ("reviewOrder", "slotOrigin", "session", "blockSequence", "blockId", "frame",
          "role", "durationLabel", "gapLabel", "connectionArm", "expectedLeaf")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def exposures(number, order):
    for index, (gap, state, duration) in enumerate(order, 1):
        need(gap in ("short", "long") and state in ("stay", "switch") and duration in ("D1", "D2"),
             "Unexpected treatment")
        before = duration if state == "stay" else {"D1": "D2", "D2": "D1"}[duration]
        for frame in range(6):
            yield dict(slotOrigin="supplement", session=str(number), blockSequence="",
                       blockId=f"{number}:supplement-336:{index}", frame=str(frame),
                       role="target" if frame else "prior",
                       durationLabel=duration if frame else before, gapLabel=gap if frame == 1 else "",
                       connectionArm="remain_connected", expectedLeaf=f"F06-S{number:02}-Q06-R336-P{index:02}-F{frame:02}.xisf")


def preserved(row):
    return {key: val for key, val in row.items() if key != "reviewOrder"}


def audit(candidate, prior, sessions):
    need(len(candidate) == 336 and len({row["expectedLeaf"].casefold() for row in candidate}) == 336,
         "Missing or duplicate XISF")
    metrics = []
    for expected in sessions:
        number = expected["session"]
        before = [row for row in prior if row["session"] == str(number)]
        after = [row for row in candidate if row["session"] == str(number)]
        need(len(before) == 144 and [row["reviewOrder"] for row in after] == list(map(str, range(1,169))),
             "Session order differs")
        need([preserved(row) for row in after[:120]+after[144:]] == [preserved(row) for row in before],
             "Established response or reconnect sequence differs")
        need(all(row["slotOrigin"] == "existing" and int(row["blockSequence"]) >= 17 for row in after[144:]),
             "Reconnect placement differs")
        new = after[120:144]
        need(len(new) == 24 and len({row["blockId"] for row in new}) == 4, "New quartet incomplete")
        treatments = expected["smallestLossCountsThenVariance"]["supplementOrder"]
        for index, treatment in enumerate(treatments):
            gap, change, duration = treatment
            frames = new[6*index:6*(index+1)]
            need([int(row["frame"]) for row in frames] == list(range(6)), "Frame order differs")
            need([row["role"] for row in frames] == ["prior"]+["target"]*5, "Role order differs")
            need([row["gapLabel"] for row in frames] == ["",gap,"","","",""], "Pause differs")
            previous = frames[0]["durationLabel"]
            need(previous in ("D1","D2") and ((previous == duration) == (change == "stay"))
                 and all(row["durationLabel"] == duration for row in frames[1:]), "Duration differs")
            need(all(row["slotOrigin"] == "supplement" and row["connectionArm"] == "remain_connected"
                     and not row["blockSequence"] and "-Q06-R336-" in row["expectedLeaf"] for row in frames),
                 "Supplement identity differs")
        reference = expected["requiredPreviousAndFinalDuration"]
        need(after[119]["durationLabel"] == new[0]["durationLabel"] == new[-1]["durationLabel"] == reference,
             "Boundary transition differs")
        metrics.append({"session": number, "preservedSlots": 144, "preservedReconnectSlots": 24,
                        "additionalPoses": 24, "durationCounts": dict(Counter(r["durationLabel"] for r in new)),
                        "treatedPauseCounts": dict(Counter(r["gapLabel"] for r in new if r["gapLabel"])),
                        "additionalGroups": 4, "transitionPreserved": True,
                        "extraCameraReadoutEvents": 24, "physicalTimeMeasured": False})
    return metrics


def main():
    parser = ArgumentParser()
    for name in ("root", "candidate", "receipt"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    pieces = []
    for name, pin in PINS.items():
        raw = (args.root / name).read_bytes()
        need(sha256(raw).hexdigest() == pin, f"Source differs: {name}")
        pieces.append(raw)
    csv_reader = csv.DictReader(StringIO(pieces[0].decode("utf-8")))
    need(tuple(csv_reader.fieldnames) == FIELDS, "Unexpected CSV schema")
    current = list(csv_reader)
    sessions = json.loads(pieces[1])["sessions"]
    need([row["session"] for row in sessions] == [1, 2], "Invalid sessions")
    candidate = []
    for spec in sessions:
        rows = [preserved(row) for row in current if row["session"] == str(spec["session"])]
        order = spec["smallestLossCountsThenVariance"]["supplementOrder"]
        extra = list(exposures(spec["session"], order))
        candidate.extend(dict(reviewOrder=str(index), **row)
                         for index,row in enumerate(rows[:120]+extra+rows[120:],1))
    out = StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(candidate)
    raw = out.getvalue().encode()
    records = list(csv.DictReader(StringIO(raw.decode())))
    proof = audit(records, current, sessions)
    mutations = [(120,"expectedLeaf",records[0]["expectedLeaf"].lower()),
                 (120,"durationLabel","bad"), (121,"gapLabel","bad"), (123,"role","prior"),
                 (145,"reviewOrder","1"), (150,"connectionArm","bad"),
                 (130,"blockSequence","17"), (170,"expectedLeaf","replacement.xisf")]
    for index, field, value in mutations:
        altered = [dict(row) for row in records]
        altered[index][field] = value
        try:
            audit(altered, current, sessions)
        except ValueError:
            continue
        raise AssertionError(f"Undetected difference for {field}")
    with args.candidate.open("xb") as file:
        file.write(raw)
    need(args.candidate.read_bytes() == raw, "Candidate changed on readback")
    receipt = {"inputPins": PINS, "candidateSha256": sha256(raw).hexdigest(),
               "reviewOnly": True, "admissionRequested": False, "acquisitionStarted": False,
               "negativeCasesRejected": len(mutations), "sessions": proof}
    with args.receipt.open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(receipt, indent=2, sort_keys=True), file=out)


if __name__ == "__main__":
    main()
