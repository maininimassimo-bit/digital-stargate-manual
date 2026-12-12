"""Archive exact R4 readback records after guardian exit."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from types import ModuleType

READER_SHA = "508b485bc363e82aaaf8ac51fade633a35dd67297a487a8e42bf9106f2c292d7"
LAB = Path("O:/BKL046-BN-node-r4-lab-v600")

def load(file):
    raw = Path(file).read_bytes()
    if sha256(raw).hexdigest() != READER_SHA:
        raise ValueError("R4_READER_PIN_MISMATCH")
    module = ModuleType("r4_readback")
    exec(compile(raw, "r4_readback", "exec"), module.__dict__)
    return module

def archive(reader, root, scope, result, records, kind):
    reader.regular(root, directory=True)
    directory = root / (scope["operation"] + "-" + scope["reservation"])
    directory.mkdir()
    for name, raw in records.items():
        if raw is None:
            continue
        file = directory / (name + ".json")
        durable_new(file, raw)
        if sha256(reader.read(file)).hexdigest() != result["sha256"][name]:
            raise IOError("R4_ARCHIVE_READBACK_MISMATCH")
    report = {**result, "kind": kind, "requestSha256": scope["requestSha256"]}
    raw = (json.dumps(report, sort_keys=True, allow_nan=False) + "\n").encode()
    file = directory / "readback.json"
    durable_new(file, raw)
    if reader.read(file) != raw:
        raise IOError("R4_ARCHIVE_REPORT_MISMATCH")
    return report

def durable_new(file, raw):
    with file.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())

def main(mode, reader_file, archive_root, *args):
    if os.environ.get("COMPUTERNAME", "").upper() != "DSG-SHARED":
        raise RuntimeError("DSG_SHARED_REQUIRED")
    reader = load(reader_file)
    raw = sys.stdin.buffer.read(2049)
    if not 0 < len(raw) <= 2048:
        raise ValueError("INVALID_SCOPE_FRAME")
    scope = reader.strict_object(raw)
    if mode == "fixture" and len(args) == 1:
        state = Path(args[0]).resolve(strict=True)
        if state.parent != LAB.resolve(strict=True):
            raise ValueError("SCRATCH_DIRECTORY_REQUIRED")
        with reader.locked_state(state):
            result, records = reader.classify(state, scope)
    elif mode == "canonical" and not args:
        result, records = reader.read_canonical(scope)
    else:
        raise ValueError("INVALID_R4_READBACK_MODE")
    print(json.dumps(archive(reader, Path(archive_root), scope, result, records, mode)))

if __name__ == "__main__":
    main(*sys.argv[1:])
