"""Observe an existing R4 grant and project the same evidence for Node and PJSR."""

from contextlib import contextmanager, ExitStack
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from types import ModuleType


ROOT = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
SOURCE = Path("O:/BKL046-Stream34-candidata-local-v11")
PINS = {
    SOURCE / "guardian_binding.py": "baced3404c75a45fbb0d8a515c170ad78a018150152a990f08a57015233c9a52",
    SOURCE / "collect_guardian_binding.py": "8773c1643fd6aa56083e068856ff3b7f6f3bb01278e533002658fd955a197315",
    ROOT / "coordinator.py": "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    ROOT / "CURRENT.json": "da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    ROOT / "MANIFEST-R4.json": "61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
}
OPERATION = "BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"
PLAN_SHA = "44295affa83d40494c39610e7f807b8473bd4cce20658d47eb9d34fb2deee63a"
SHA = re.compile("[0-9a-f]{64}")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def load_pinned(path, name):
    raw = path.read_bytes()
    need(digest(raw) == PINS[path], "DECAM_R4_CODE_PIN")
    module = ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    try:
        exec(compile(raw, str(path), "exec"), module.__dict__)
        return module
    except BaseException:
        sys.modules.pop(name)
        raise


load_pinned(SOURCE / "guardian_binding.py", "guardian_binding")
reads = load_pinned(SOURCE / "collect_guardian_binding.py", "_decam_guardian_reads")
r4 = load_pinned(ROOT / "coordinator.py", "_decam_installed_r4")


def session_of(pid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    query = kernel.ProcessIdToSessionId
    query.argtypes = [wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    query.restype = wintypes.BOOL
    session = wintypes.DWORD()
    if not query(pid, ctypes.byref(session)):
        raise ctypes.WinError(ctypes.get_last_error())
    return session.value


def absent(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    return False


def same(actual, expected):
    return type(actual) is dict and actual.keys() == expected.keys() and all(
        type(actual[key]) is type(value) and actual[key] == value for key, value in expected.items()
    )


def installed_material():
    current = reads.read_stable(ROOT / "CURRENT.json", limit=65536)
    manifest = reads.read_stable(ROOT / "MANIFEST-R4.json", limit=65536)
    code = reads.read_stable(ROOT / "coordinator.py", limit=65536)
    actual = (current, manifest, code)
    expected = tuple(PINS[ROOT / leaf] for leaf in ("CURRENT.json", "MANIFEST-R4.json", "coordinator.py"))
    need(tuple(digest(row[0]) for row in actual) == expected, "DECAM_R4_INSTALLED_PIN")
    return actual


@contextmanager
def _observe_existing(state, *, scope, ack, grant, guardian_pid, parent_pid=None, caller_pid=None,
                      caller_filetime=None):
    scope, ack, grant = dict(scope), dict(ack), dict(grant)
    caller = os.getppid() if caller_pid is None else caller_pid
    parent = os.getpid() if parent_pid is None else parent_pid
    pids = (caller, guardian_pid, parent)
    need(all(type(pid) is int and 0 < pid < 2**32 for pid in pids) and len(set(pids)) == 3
         and scope["operation"] == OPERATION and scope["originalParentPid"] == parent
         and type(scope["originalParentPid"]) is int and type(scope["session"]) is int and scope["session"] > 0
         and type(scope["originalParentFiletime"]) is str
         and re.fullmatch("[1-9][0-9]{0,19}", scope["originalParentFiletime"]),
         "DECAM_R4_PARENT_SCOPE")
    need((caller_pid is None and caller_filetime is None)
         or (type(caller_filetime) is str and re.fullmatch("[1-9][0-9]{0,19}",caller_filetime)),
         "DECAM_R4_CALLER_BINDING")
    filetime = scope["originalParentFiletime"]
    reservation = scope["reservation"]
    need(type(reservation) is str and re.fullmatch(
        "[0-9a-f]{8}-[0-9a-f]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}", reservation),
         "DECAM_R4_RESERVATION_FORMAT")
    need(same(ack, dict(status="ORIGINAL_BOUND", pid=parent, creationFiletime=filetime, callerPid=caller)),
         "DECAM_R4_ORIGINAL_ACK")
    current_sha, manifest_sha = (PINS[ROOT / f] for f in ("CURRENT.json", "MANIFEST-R4.json"))
    need(same(grant, dict(operation=OPERATION, reservation=reservation, milestone="BKL-046",
                          guardianPid=guardian_pid, currentSha256=current_sha, r4ManifestSha256=manifest_sha,
                          activeSha256=grant["activeSha256"], originalSha256=grant["originalSha256"]))
         and all(type(grant[k]) is str and SHA.fullmatch(grant[k]) for k in ("activeSha256", "originalSha256")),
         "DECAM_R4_GRANT_SCOPE")
    installed = installed_material()
    release = state / f"{reservation}-released.json"
    expected_owned = dict(pid=parent, creationFiletime=int(filetime), callerPid=caller)
    expected_active = dict(protocol="DSG_PI_SERIAL_V1", operation=OPERATION, reservation=reservation,
                           milestone="BKL-046", coordinatorPid=guardian_pid)

    def records():
        need(absent(release), "DECAM_R4_ALREADY_RELEASED")
        active, acquired, original = rows = reads.read_records(state, guardian_pid)
        lease = json.loads(active[0])
        need(active[0] == acquired[0] and same(lease, dict(expected_active, startedUTC=lease["startedUTC"]))
             and isinstance(lease["startedUTC"], str)
             and same(json.loads(original[0]), expected_owned), "DECAM_R4_RECORD_SCOPE")
        need(digest(active[0]) == grant["activeSha256"] and digest(original[0]) == grant["originalSha256"]
             and absent(release), "DECAM_R4_RECORD_PIN")
        return rows

    observers = reads.ProcessObservers(r4.toolhelp)
    with ExitStack() as stack:
        handles = {pid: stack.enter_context(observers.open(pid)) for pid in pids}
        baseline = observers.sample(handles)
        if caller_pid is not None:
            need(str(baseline[caller]["creationFiletime"]) == caller_filetime, "DECAM_R4_CALLER_FILETIME")
        need(str(baseline[parent]["creationFiletime"]) == filetime
             and baseline[parent]["parentPid"] == baseline[guardian_pid]["parentPid"] == caller
             and baseline[caller]["creationFiletime"] <= baseline[guardian_pid]["creationFiletime"]
             <= baseline[parent]["creationFiletime"]
             and session_of(parent) == session_of(caller) == scope["session"], "DECAM_R4_PROCESS_RELATION")
        original_records = records()
        common = dict(operation=OPERATION, reservation=reservation, session=scope["session"],
                      currentSha256=current_sha, activeSha256=grant["activeSha256"],
                      originalSha256=grant["originalSha256"])

        def verify():
            need(records() == original_records and installed_material() == installed
                 and observers.sample(handles) == baseline and session_of(parent) == scope["session"]
                 and records() == original_records, "DECAM_R4_LIVENESS_DRIFT")
            return dict(
                renderer=dict(common, guardianPid=guardian_pid, parentPid=parent, callerPid=caller,
                              parentFiletime=filetime, descriptorSha256=PLAN_SHA),
                node=dict(common, originalParentPid=parent, r4ManifestSha256=manifest_sha),
            )

        verify()
        yield verify


def observe_existing(**binding):
    return _observe_existing(ROOT / "state", **binding)
