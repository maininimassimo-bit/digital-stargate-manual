from contextlib import contextmanager
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


NAMES = ("receipt.json", "console.bin", "console-evidence.json")
MODULE = runpy.run_path(str(Path(__file__).with_name("custodisci.py")))


@contextmanager
def reject(expected):
    try:
        yield
    except (ValueError, OSError) as exc:
        observed = getattr(exc, "winerror", None) if isinstance(exc, OSError) else str(exc)
        if observed != expected:
            raise
    else:
        raise AssertionError(f"Expected refusal {expected!r}")


def init(stage):
    stage.mkdir()
    pin = MODULE["pin_stage"](stage)
    for name in NAMES:
        (stage / name).write_bytes(name.encode("ascii"))
    return pin


def main():
    report = Path(sys.argv[1])
    with tempfile.TemporaryDirectory(prefix="bkl046-n11b-evidence-", dir="O:/") as scratch:
        root = Path(scratch)
        stage = root / "stage"
        pin = init(stage)
        custody = MODULE["primitives"]()
        kernel = custody["kernel"]()
        with (stage / "console.bin").open("rb+") as writer:
            assert writer.read() == b"console.bin"
            with reject(32), MODULE["hold"](stage, pin):
                raise AssertionError("active writer accepted")
        with MODULE["hold"](stage, pin) as evidence:
            native_write_attempt = "from pathlib import Path; import sys; Path(sys.argv[1]).write_bytes(b'changed')"
            child = subprocess.run([sys.executable, "-I", "-B", "-c", native_write_attempt, str(stage / "console.bin")],
                                   capture_output=True, timeout=10)
            assert child.returncode != 0 and b"PermissionError" in child.stderr
            for name in NAMES:
                with reject(32):
                    handle = custody["open_path"](kernel, stage / name, 0x40000000, 0)
                    kernel.CloseHandle(handle)
                with reject(32):
                    (stage / name).unlink()
            assert evidence.read_receipt() == b"receipt.json"
            assert evidence.read_pjsr_log() == (b"console.bin", b"console-evidence.json")
        (stage / "console.bin").write_bytes(b"released")
        assert (stage / "console.bin").read_bytes() == b"released"
        foreign = root / "other"
        init(foreign)
        with reject("N11B_EVIDENCE_STAGE_ID"), MODULE["hold"](foreign, pin):
            raise AssertionError("foreign stage accepted")
        (stage / "console.bin").unlink()
        with reject(2), MODULE["hold"](stage, pin):
            raise AssertionError("missing file accepted")
        (stage / "console.bin").write_bytes(b"")
        with reject("N11B_EVIDENCE_FILE_SIZE"), MODULE["hold"](stage, pin):
            raise AssertionError("empty file accepted")
        (stage / "console.bin").write_bytes(bytes(262145))
        with reject("N11B_EVIDENCE_FILE_SIZE"), MODULE["hold"](stage, pin):
            raise AssertionError("oversized file accepted")
        (stage / "console.bin").unlink()
        os.link(foreign / "console.bin", stage / "console.bin")
        with reject("N11B_EVIDENCE_FILE_TYPE"), MODULE["hold"](stage, pin):
            raise AssertionError("hardlink accepted")
        (stage / "console.bin").unlink()
        original = stage.with_name("old-stage")
        stage.rename(original)
        replacement_pin = init(stage)
        assert replacement_pin != pin
        with reject("N11B_EVIDENCE_STAGE_ID"), MODULE["hold"](stage, pin):
            raise AssertionError("replacement accepted")
    outcome = dict(schema="BKL046_N11B_WINDOWS_EVIDENCE_CUSTODY_WITNESS_V1",
                   writeDeniedWhileHeld=True, childWriteDenied=True, deleteDeniedWhileHeld=True,
                   sameHandleReadback=True, activeWriterRejected=True, writeRestoredAfterClose=True, unknownStageRejected=True,
                   missingEvidenceRejected=True, emptyEvidenceRejected=True, oversizedEvidenceRejected=True,
                   hardlinkRejected=True, replacedStageRejected=True, nativePixInsightExecuted=False,
                   canonicalCoordinatorAccess=False)
    with report.open("x", encoding="utf-8") as output:
        json.dump(outcome, output, indent=2)
        output.write("\n")
    print(json.dumps(outcome))


if __name__ == "__main__":
    main()
