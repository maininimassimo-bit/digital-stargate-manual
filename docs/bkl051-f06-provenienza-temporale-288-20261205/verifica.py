"""Check declared exposure edges for the pinned 288-slot review sequence."""
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from pathlib import Path

ROSTER_PIN = "19de610a4a0ce8e9e785bf09089d729a62102e01b19f7b4381fc18451f688fbb"
CLOCK_PIN = "292b9d24c119a85281a7949f6569c40e423e6e7edc8b27485430228ee4d09dfe"
EVIDENCE_SCHEMA = "BKL051_F06_DECLARED_PHYSICAL_EDGE_EVIDENCE_REVIEW_288_V1"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read_clock(path):
    raw = Path(path).read_bytes()
    need(digest(raw) == CLOCK_PIN, "CLOCK_IMPLEMENTATION_PIN")
    namespace = {"__name__": "pinned_f06_clock"}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace


def validate(clock_path, roster_raw, telemetry_raw, evidence_raw, *, tolerance_us, rate_error_ppm):
    need(digest(roster_raw) == ROSTER_PIN, "REVIEW_ROSTER_PIN")
    core = read_clock(clock_path)
    roster = list(csv.DictReader(StringIO(roster_raw.decode("utf-8"))))
    telemetry, evidence = map(core["read_document"], (telemetry_raw, evidence_raw))
    need(evidence["schema"] == EVIDENCE_SCHEMA and evidence["rosterSha256"] == ROSTER_PIN,
         "REVIEW_EVIDENCE_BINDING")
    need(evidence["telemetrySha256"] == digest(telemetry_raw), "F06_CLOCK_TELEMETRY_PIN")
    tolerance = Fraction(core["integer"](tolerance_us, positive=True), 1000)
    need(core["integer"](evidence["toleranceUs"], positive=True) == tolerance_us, "F06_CLOCK_TOLERANCE_POLICY")
    core["integer"](rate_error_ppm)
    need([s["session"] for s in telemetry] == [1, 2] ==
         [s["session"] for s in evidence["sessions"]], "F06_CLOCK_SESSION_ID")
    reported = []
    used_names, used_hashes = set(), set()
    for observed, witness in zip(telemetry, evidence["sessions"], strict=True):
        session = observed["session"]
        need(observed["clockAlignmentAttestationSha256"] == witness["clockAlignmentAttestationSha256"],
             "F06_CLOCK_ATTESTATION_BINDING")
        need(core["integer"](witness["rateErrorPpm"]) == rate_error_ppm, "F06_CLOCK_RATE_POLICY")
        clock = core["Clock"](witness)
        frames = []
        need(len(observed["blocks"]) == 24, "REVIEW_BLOCK_COUNT")
        for sequence, block in enumerate(observed["blocks"], 1):
            need(len(block["frames"]) == 5, "REVIEW_BLOCK_FRAME_COUNT")
            frames.extend((sequence, block["id"], i, frame)
                          for i, frame in enumerate((block["prior"], *block["frames"])))
        slots = [slot for slot in roster if int(slot["session"]) == session]
        need(len(slots) == len(frames) == len(witness["frames"]) == 144, "REVIEW_SLOT_COUNT")
        previous_end = None
        widths, gap_widths = [], []
        for slot, (seq, bid, index, frame), edge in zip(slots, frames, witness["frames"], strict=True):
            ordinal = int(slot["reviewOrder"])
            canonical = int(slot["blockSequence"]) if slot["blockSequence"] else None
            expected = (ordinal, slot["slotOrigin"], canonical, slot["blockId"], int(slot["frame"]))
            declared = tuple(edge[key] for key in ("reviewOrder", "slotOrigin", "canonicalBlockSequence", "blockId", "frame"))
            need(type(declared[0]) is int and type(declared[4]) is int and
                 (declared[2] is None or type(declared[2]) is int) and
                 expected == declared and seq == (ordinal-1)//6+1 and bid == slot["blockId"]
                 and index == int(slot["frame"]), "REVIEW_SLOT_BINDING")
            name, sha = frame["name"].casefold(), frame["sha256"]
            need(name not in used_names and sha not in used_hashes, "REVIEW_REUSED_ORIGINAL")
            start, end = core["measured"](frame, edge, clock, tolerance)
            used_names.add(name)
            used_hashes.add(sha)
            if previous_end is not None:
                gap = core["gap_between"](previous_end, start)
                need(gap[0] > 0, "F06_CLOCK_FRAMES_OVERLAP")
                if index == 1:
                    gap_widths.append(gap[1]-gap[0])
            previous_end = end
            widths.extend(endpoints[1]-endpoints[0] for endpoints in (start, end))
        reported.append({"session":session, "checkedFrames":len(frames), "checkedPriorToFirstGaps":len(gap_widths),
                         "maxEdgeIntervalWidthMs":float(max(widths)), "maxGapIntervalWidthMs":float(max(gap_widths))})
    return {"schema":"BKL051_F06_REVIEW_288_EDGE_CHECK_V1", "sessions":reported,
            "rosterSha256":ROSTER_PIN, "telemetrySha256":digest(telemetry_raw), "evidenceSha256":digest(evidence_raw),
            "cameraOrAttestationsAuthenticated":False, "productionQualified":False, "admissionRequested":False}

if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("clock", "roster", "telemetry", "evidence", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--tolerance-us", type=int, required=True)
    parser.add_argument("--rate-error-ppm", type=int, required=True)
    args = parser.parse_args()
    result = validate(args.clock, *(path.read_bytes() for path in (args.roster, args.telemetry, args.evidence)),
                      tolerance_us=args.tolerance_us, rate_error_ppm=args.rate_error_ppm)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False), file=out)
