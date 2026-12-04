"""Hold native N11B evidence as read-only Windows file handles."""
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import msvcrt
import os
from pathlib import Path
import stat


CUSTODY_PIN = "f9d17462e6ed31c52886a9dac7415b2f4a1fd1eac551a3f80b966cbdd6d85664"
CUSTODY = Path(__file__).resolve().parents[1] / "BKL046-MARS-v12-custodia-testimone-20261204" / "custodia.py"
LIMITS = {"receipt.json": 1_000_000, "console.bin": 262_144, "console-evidence.json": 8192}


def need(ok, code):
    if not ok:
        raise ValueError(code)


def primitives():
    raw = CUSTODY.read_bytes()
    need(sha256(raw).hexdigest() == CUSTODY_PIN, "N11B_EVIDENCE_CUSTODY_PIN")
    namespace = {"__file__": str(CUSTODY)}
    exec(compile(raw, str(CUSTODY), "exec"), namespace)
    return namespace


@contextmanager
def directories(stage):
    need(type(stage) is type(Path()) and stage.drive == "O:" and stage.is_absolute()
         and stage.anchor == "O:\\" and len(stage.parts) >= 2 and stage.resolve(strict=True) == stage,
         "N11B_EVIDENCE_STAGE_PATH")
    custody = primitives()
    kernel = custody["kernel"]()
    with ExitStack() as stack:
        for directory in (*reversed(stage.parents), stage):
            handle = custody["hold_directory"](kernel, stack, directory)
        yield custody, kernel, stack, custody["identity"](kernel, handle)


def pin_stage(stage):
    with directories(stage) as (_, _, _, stage_id):
        return stage_id


def open_evidence(custody, kernel, stack, path, limit, stage_id):
    handle = custody["open_path"](kernel, path, custody["GENERIC_READ"], custody["FILE_FLAG_OPEN_REPARSE_POINT"])
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        kernel.CloseHandle(handle)
        raise
    try:
        stream = os.fdopen(fd, "rb", buffering=0)
    except BaseException:
        os.close(fd)
        raise
    stack.enter_context(stream)
    fs_id = custody["identity"](kernel, handle)
    need(fs_id[:16] == stage_id[:16], "N11B_EVIDENCE_OTHER_VOLUME")

    def read():
        source = os.fstat(fd)
        need(stat.S_ISREG(source.st_mode) and not source.st_file_attributes & custody["REPARSE"]
             and source.st_nlink == 1, "N11B_EVIDENCE_FILE_TYPE")
        need(0 < source.st_size <= limit, "N11B_EVIDENCE_FILE_SIZE")
        stream.seek(0)
        data = stream.read(source.st_size + 1)
        need(len(data) == source.st_size, "N11B_EVIDENCE_SHORT_READ")
        return data

    read()
    return fs_id, read


@contextmanager
def hold(stage, expected_stage_id):
    """Provide fresh reads from the same three handles until scope exit."""
    with directories(stage) as (custody, kernel, stack, stage_id):
        need(stage_id == expected_stage_id, "N11B_EVIDENCE_STAGE_ID")
        held = {leaf: open_evidence(custody, kernel, stack, stage / leaf, limit, stage_id)
                for leaf, limit in LIMITS.items()}
        need(len({key for key, _ in held.values()}) == len(LIMITS), "N11B_EVIDENCE_ALIASED")
        read_receipt = held["receipt.json"][1]
        read_transcript = held["console.bin"][1]
        read_seal = held["console-evidence.json"][1]

        class Evidence:
            def read_receipt(self):
                return read_receipt()

            def read_pjsr_log(self):
                return read_transcript(), read_seal()

        yield Evidence()
