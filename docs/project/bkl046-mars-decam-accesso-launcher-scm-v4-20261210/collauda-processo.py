"""Verify that the native-owner adapter preserves the child handle."""

from contextlib import ExitStack
import ctypes as ct
from ctypes import wintypes as w
from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "proprietario.py"))
ACCESS = API["load"](API["ACCESS"], API["ACCESS_SHA"])


def refuse(attempt, expected):
    try:
        attempt()
    except ValueError as error:
        assert str(error) == expected, str(error)
    else:
        raise AssertionError(expected)


def main():
    cls, _ = API["owner_type"]()
    program = Path(sys.executable)
    with program.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    session = w.DWORD()
    assert ACCESS["process_session"](os.getpid(), ct.byref(session))
    assert session.value > 0
    sid = ct.c_void_p()
    assert ACCESS["parse_sid"](ACCESS["OPERATOR_SID"], ct.byref(sid))
    try:
        sid_bytes = ct.string_at(sid, ACCESS["sid_length"](sid))
    finally:
        ACCESS["free"](sid)
    command = (str(program), "-I", "-S", "-B", "-c", "import time; time.sleep(20)")
    options = dict(cwd=ROOT, env=dict(os.environ), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    owner = cls(image=program, image_sha256=digest, session=session.value, assert_live=lambda: True)
    try:
        child = owner.launch(command, **options)
        assert child is owner.child and owner.observe()["pid"] == child.pid
        with ExitStack() as stack:
            handle = ACCESS["open_process"](ACCESS["QUERY_AND_WAIT"] | ACCESS["READ_CONTROL"], False, child.pid)
            assert handle
            stack.callback(ACCESS["close_handle"], handle)
            _, acl = ACCESS["read_acl"](handle, stack)
            assert [row for row in acl if row[3] == sid_bytes] == [(0, 0, ACCESS["QUERY_AND_WAIT"], sid_bytes)]
        refuse(lambda: owner.launch(command, **options), "DECAM_PROCESS_LAUNCH_ALREADY_ATTEMPTED")
    finally:
        if owner.child is not None and owner.child.poll() is None:
            owner.child.kill()
            owner.child.wait(timeout=5)

    checks = iter((True, True, True, False))
    uncertain = cls(image=program, image_sha256=digest, session=session.value, assert_live=lambda: next(checks))
    try:
        refuse(lambda: uncertain.launch(command, **options), "DECAM_PROCESS_ADMISSION")
        child = uncertain.child
        assert child is not None and child.poll() is None
        refuse(lambda: uncertain.launch(command, **options), "DECAM_PROCESS_LAUNCH_ALREADY_ATTEMPTED")
        assert uncertain.child is child
    finally:
        if uncertain.child is not None and uncertain.child.poll() is None:
            uncertain.child.kill()
            uncertain.child.wait(timeout=5)
    print(json.dumps({"actualWindowsChildAndHandlePreserved": True, "queryAndWaitOnlyReadback": True,
                      "launchedChildRetainedOnGuardFailure": True, "retryDenied": True,
                      "actualServiceTokenUsed": False, "admissionRequested": False, "pixInsightStarted": False}, indent=2))


if __name__ == "__main__":
    main()
