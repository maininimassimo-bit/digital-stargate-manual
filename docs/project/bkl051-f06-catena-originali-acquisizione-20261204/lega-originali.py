"""Join the frozen capture slots to the source records and the pinned XISF verifier."""
import argparse
import csv
from hashlib import file_digest, sha256
from io import StringIO
import json
import os
from pathlib import Path
import re
import stat

BASE = Path(__file__).parent.parent
DESIGN = BASE / "BKL051-F06-confondimento-ordine-pausa-20261204/riscontro.json"
BRIDGE = BASE / "BKL051-F06-telemetria-header-XISF-20261204/incrocia.py"
ROSTER = BASE / "BKL051-F06-fascicolo-acquisizione-695A-M-20261204/sequenza-240-pose.csv"
BRIDGE_SHA = "1b133f44afd2d62032549ac08095c01637939acf5d02753797b1b7f79bb9d4af"
ROSTER_SHA = "2aef6057de3920919efb55b785129359dfd6518a5b7473417cb9f76959cfa877"
PIN = re.compile(r"[a-f0-9]{64}")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return sha256(raw).hexdigest()


def signature(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_nlink, info.st_file_attributes)


def original_source(root, leaf, pin, seen):
    need(isinstance(pin, str) and PIN.fullmatch(pin), "SOURCE_PIN")
    path = root / leaf
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and not before.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
         and before.st_nlink == 1 and before.st_size > 0, "SOURCE_SCOPE")
    signature_before = signature(before)
    identity = signature_before[:2]
    need(identity not in seen and pin not in seen, "SOURCE_REUSE")
    with path.open("rb") as stream:
        # Windows path and handle queries can report different creation times after replacement.
        # Compare identity, size and mtime across APIs, and the full signature across path queries.
        need(signature(os.fstat(stream.fileno()))[:4] == signature_before[:4], "SOURCE_CHANGED")
        observed = file_digest(stream, "sha256").hexdigest()
    need(signature(path.lstat()) == signature_before, "SOURCE_CHANGED")
    need(observed == pin, "SOURCE_HASH")
    seen.update((identity, pin))
    return {"file": leaf, "sha256": observed, "bytes": before.st_size}


def bind_sources(plan, sessions, root):
    root = root.resolve(strict=True)
    records = [("camera-attestation.original", plan["cameraIdentityAttestationSha256"])]
    need(len(sessions) == 2 and {s["session"] for s in sessions} == {1, 2}, "SOURCE_SESSION")
    for session in sorted(sessions, key=lambda row: row["session"]):
        label = session["session"]
        records.extend(((f"session-{label}-acquisition.original", session["acquisitionLogSha256"]),
                        (f"session-{label}-clock.original", session["clockAlignmentAttestationSha256"])))
    seen = set()
    return [original_source(root, leaf, pin, seen) for leaf, pin in records]


def join_slots(raw, sessions):
    need(sha(raw) == ROSTER_SHA, "CAPTURE_ROSTER_PIN")
    slots = sorted(csv.DictReader(StringIO(raw.decode("utf-8"))),
                   key=lambda row: (int(row["session"]), int(row["blockSequence"]), int(row["frame"])))
    actual = []
    for session in sorted(sessions, key=lambda row: row["session"]):
        for sequence, block in enumerate(session["blocks"], start=1):
            for index, frame in enumerate((block["prior"], *block["frames"])):
                key = (str(session["session"]), str(sequence), block["id"], str(index))
                actual.append((key, frame))
    need(len(slots) == len(actual) == 240, "CAPTURE_SLOT_COUNT")
    result = []
    for slot, (key, frame) in zip(slots, actual, strict=True):
        need(key == tuple(slot[k] for k in ("session", "blockSequence", "blockId", "frame")),
             "CAPTURE_SLOT_ORDER")
        result.append({"slot": slot["expectedLeaf"], "original": frame["name"],
                       "sha256": frame["sha256"], "headerSha256": frame["headerSha256"]})
    return result


def loader():
    raw = BRIDGE.read_bytes()
    need(sha(raw) == BRIDGE_SHA, "CAPTURE_BRIDGE_PIN")
    scope = {"__file__": str(BRIDGE), "__name__": "pinned_f06_header_bridge"}
    exec(compile(raw, str(BRIDGE), "exec"), scope)
    return scope["run"]


def check(plan_path, telemetry_path, originals, source_dir):
    plan_raw, telemetry_raw = plan_path.read_bytes(), telemetry_path.read_bytes()
    plan, sessions = map(json.loads, (plan_raw, telemetry_raw))
    sources = bind_sources(plan, sessions, source_dir)
    slots = join_slots(ROSTER.read_bytes(), sessions)
    bridge = loader()(DESIGN, plan_path, telemetry_path, originals)
    need(bridge["checkedHeaders"] == len(slots), "CAPTURE_HEADER_COUNT")
    need(plan_raw == plan_path.read_bytes() and telemetry_raw == telemetry_path.read_bytes(),
         "CAPTURE_INPUT_CHANGED")
    need(sources == bind_sources(plan, sessions, source_dir), "CAPTURE_SOURCE_CHANGED")
    return {"schema": "BKL051_F06_CAPTURE_SOURCE_BINDING_V1", "sourceFiles": sources,
            "slots": slots, "headerBridge": bridge,
            "planSha256": sha(plan_raw), "telemetrySha256": sha(telemetry_raw),
            "cameraAndClockCryptographicAttestationsVerified": False,
            "claimedDatasetOrigin": "UNVERIFIED_BY_THIS_TOOL"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plan", "telemetry", "originals", "sources", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    result = check(args.plan, args.telemetry, args.originals, args.sources)
    with args.out.open("x", encoding="utf-8", newline="\n") as file:
        print(json.dumps(result, indent=2, sort_keys=True), file=file)


if __name__ == "__main__":
    main()
