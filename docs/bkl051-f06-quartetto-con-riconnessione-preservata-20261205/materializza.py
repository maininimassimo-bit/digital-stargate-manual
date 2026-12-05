"""Render and audit a review-only F06 supplement without changing existing slots."""
import csv
from collections import Counter
import hashlib
from io import StringIO
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parent.parent
SOURCE = ROOT / "BKL051-F06-roster-candidato-controbilanciato-20261205/sequenza-240-pose-candidata-per-revisione.csv"
SOURCE_PIN = "ad171d0205e0845941adfa05ee8025762de5e27f69751519578d45ba8520791b"
SELECTION = ROOT / "BKL051-F06-quartetto-con-riconnessione-preservata-20261205/selezione.json"
SELECTION_PIN = "8b16142014cebf48fc167b2196b24b41c5acbdf6dbd9877172991e07034ad8e0"
FIELDS = ["session", "blockSequence", "blockId", "frame", "role",
          "durationLabel", "gapLabel", "connectionArm", "expectedLeaf"]
REVIEW_FIELDS = ["reviewOrder", "slotOrigin", *FIELDS]


def pinned(path, wanted):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != wanted:
        raise ValueError(f"Pin differs for {path.name}")
    return data


def duration_before(change, duration):
    if change == "stay":
        return duration
    return "D2" if duration == "D1" else "D1"


def build(original, selection):
    candidate = []
    for s, group in enumerate(selection["sessions"], 1):
        if group["session"] != s or len(group["additionalTreatments"]) != 4:
            raise ValueError("Invalid supplemental quartet")
        session_rows = [r for r in original if r["session"] == str(s)]
        connected = [r for r in session_rows if int(r["blockSequence"]) <= 16]
        reconnection = [r for r in session_rows if int(r["blockSequence"]) > 16]
        extra = []
        for n, (gap, change, duration) in enumerate(group["additionalTreatments"], 1):
            for f in range(6):
                extra.append(dict(session=str(s), blockSequence="", blockId=f"{s}:supplement:{n}",
                                  frame=str(f), role="target" if f else "prior",
                                  durationLabel=duration if f else duration_before(change, duration),
                                  gapLabel=gap if f == 1 else "", connectionArm="remain_connected",
                                  expectedLeaf=f"F06-S{s:02}-Q05-P{n:02}-F{f:02}.xisf"))
        ordered = ([("existing", r) for r in connected]
                   + [("supplement", r) for r in extra]
                   + [("existing", r) for r in reconnection])
        candidate.extend(dict(reviewOrder=str(i), slotOrigin=origin, **r)
                         for i, (origin, r) in enumerate(ordered, 1))
    return candidate


def audit(rows, original, selection):
    if len(rows) != 288 or len({r["expectedLeaf"].casefold() for r in rows}) != 288:
        raise ValueError("Missing or repeated filename")
    originals = [{k: r[k] for k in FIELDS} for r in rows if r["slotOrigin"] == "existing"]
    key = lambda r: (int(r["session"]), int(r["blockSequence"]), int(r["frame"]))
    if originals != sorted(original, key=key):
        raise ValueError("Existing slots changed")
    result = []
    for s, group in enumerate(selection["sessions"], 1):
        session = [r for r in rows if int(r["session"]) == s]
        if [int(r["reviewOrder"]) for r in session] != list(range(1, 145)):
            raise ValueError("Noncontiguous review order")
        extra = session[96:120]
        if any(r["slotOrigin"] != "supplement" or r["blockSequence"] or r["connectionArm"] != "remain_connected"
               for r in extra):
            raise ValueError("Supplement overlaps canonical sequence or is misplaced")
        if any(r["slotOrigin"] != "existing" or int(r["blockSequence"]) < 17 for r in session[120:]):
            raise ValueError("Reconnection slots moved out of their review group")
        for i, (gap, change, duration) in enumerate(group["additionalTreatments"]):
            frames = extra[6*i:6*i+6]
            if [r["frame"] for r in frames] != [str(f) for f in range(6)]:
                raise ValueError("Supplement frame ordering differs")
            if [r["durationLabel"] for r in frames] != [duration_before(change, duration)]+[duration]*5:
                raise ValueError("Supplement duration differs")
            if [r["gapLabel"] for r in frames] != ["", gap, "", "", "", ""]:
                raise ValueError("Supplement pause differs")
        prior_tail = session[95]["durationLabel"]
        control_prior = session[120]["durationLabel"]
        if (extra[0]["durationLabel"] != prior_tail or extra[-1]["durationLabel"] != prior_tail
                or session[120]["connectionArm"] != group["firstControlArm"]
                or (extra[-1]["durationLabel"] != control_prior) != group["originalTransitionToReconnectChangesDuration"]):
            raise ValueError("Treatment transition at control boundary changed")
        result.append(dict(session=s, addedPoses=24, preservedReconnectPoses=24,
                           additionalDurations=dict(Counter(r["durationLabel"] for r in extra)),
                           additionalPauses=dict(Counter(r["gapLabel"] for r in extra if r["gapLabel"])),
                           preservedControlBoundary=True,
                           firstControlArm=session[120]["connectionArm"],
                           finalSupplementToFirstReconnectChangesDuration=
                           extra[-1]["durationLabel"] != control_prior))
    return result


def main():
    out = Path(sys.argv[1])
    raw = pinned(SOURCE, SOURCE_PIN)
    origin_csv = csv.DictReader(StringIO(raw.decode("utf-8")))
    if origin_csv.fieldnames != FIELDS:
        raise ValueError("Unexpected source schema")
    original = list(origin_csv)
    selection = json.loads(pinned(SELECTION, SELECTION_PIN))
    rows = build(original, selection)
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=REVIEW_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    data = stream.getvalue().encode()
    reread = list(csv.DictReader(StringIO(data.decode())))
    sessions = audit(reread, original, selection)
    malformed = [(96, "durationLabel", "invalid"), (117, "expectedLeaf", rows[0]["expectedLeaf"]),
                 (120, "reviewOrder", "3"), (144, "role", "invalid"), (114, "blockSequence", "2")]
    for index, field, value in malformed:
        records = [dict(r) for r in reread]
        records[index][field] = value
        try:
            audit(records, original, selection)
        except ValueError:
            continue
        raise AssertionError(f"Unexpected acceptance for {field}")
    with out.open("xb") as f:
        f.write(data)
    if out.read_bytes() != data:
        raise ValueError("Review roster differs on readback")
    print(json.dumps({"schema":"BKL051_F06_BOUNDARY_PRESERVING_REVIEW_ROSTER_V1",
                      "baseSha256":SOURCE_PIN, "selectionSha256":SELECTION_PIN,
                      "candidateSha256":hashlib.sha256(data).hexdigest(),
                      "preservedBasePoses":240, "additionalPoses":48, "negativeCases": len(malformed),
                      "sessions":sessions, "productionSchema":False, "approvedAcquisitionPlan":False,
                      "admissionRequested":False, "acquisitionStarted":False}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
