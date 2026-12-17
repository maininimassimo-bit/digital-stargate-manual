"""Stage the signed DECam job and handoff together before any SCM start."""

import argparse
from contextlib import ExitStack, contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import socket
import stat
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
INSTALLATION = Path("C:/ProgramData/DSG-DECam-V4/operativo-r5")
INSTALLATION_PIN = "3498133e1d0ad24400a291f99f973a661381364bb60cf5c39331784f31073d39"
PYTHON = Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PYTHON_PIN = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
GH_PIN = "77437defc10c5cf35ca0d25d626d58a5210de8ad10bf270c02df4630754bcd69"
ATTEST = ROOT.parent / "BKL046-MARS-DECam-Attestazione-V4-20261210/attestazione.py"
ATTEST_PIN = "98e3e5b3da1779696ac43812592807623107ddd6f1784eee2d845825df675c52"
ACCESS_PIN = "655cbd06c9a03f0e740d04a1456c95d0e523e4a27e6129ac943eab2ae435e37b"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, expected=None):
    raw = path.read_bytes()
    if expected is not None:
        need(digest(raw) == expected, "DECAM_SCM_DELIVERY_DEPENDENCY")
    return raw


@contextmanager
def retained(path):
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    open_file = kernel.CreateFileW
    open_file.argtypes = [w.LPCWSTR,w.DWORD,w.DWORD,ct.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
    open_file.restype = w.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [w.HANDLE]
    close.restype = w.BOOL
    need(path.is_absolute() and path.resolve(strict=True) == path, "DECAM_SCM_DELIVERY_PATH")
    with ExitStack() as stack:
        chain = {}
        last = None
        for leaf in (*reversed(path.parents), path):
            handle = open_file(str(leaf), 0x20080, 3, None, 3, 0x02200000, None)
            if handle == ct.c_void_p(-1).value:
                raise ct.WinError(ct.get_last_error())
            stack.callback(close, handle)
            fact = leaf.lstat()
            need(stat.S_ISDIR(fact.st_mode) and not fact.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                 "DECAM_SCM_DELIVERY_DIRECTORY")
            chain[leaf] = (fact.st_dev, fact.st_ino, fact.st_birthtime_ns)
            last = handle

        def verify():
            for leaf, expected in chain.items():
                current = leaf.lstat()
                need((current.st_dev,current.st_ino,current.st_birthtime_ns)==expected
                     and not current.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                     "DECAM_SCM_DELIVERY_DIRECTORY_DRIFT")

        verify()
        yield last, verify


def check_acl(api, directory):
    kind = ct.c_void_p
    with ExitStack() as stack:
        owner, acl, descriptor = kind(), kind(), kind()
        code = api["get_info"](directory, 1, 5, ct.byref(owner), None, ct.byref(acl), None, ct.byref(descriptor))
        if descriptor:
            stack.callback(api["free"], descriptor)
        api["error_code"](code)
        need(bool(owner) and bool(acl), "DECAM_SCM_DELIVERY_DACL")
        security = ct.WinDLL("advapi32", use_last_error=True)
        control = security.GetSecurityDescriptorControl
        control.argtypes = [kind, ct.POINTER(w.WORD), ct.POINTER(w.DWORD)]
        control.restype = w.BOOL
        flags, revision = w.WORD(), w.DWORD()
        need(control(descriptor,ct.byref(flags),ct.byref(revision)) and flags.value & 0x1000,
             "DECAM_SCM_DELIVERY_DACL_INHERITANCE")

        def sid(raw):
            value = kind()
            if not api["parse_sid"](raw, ct.byref(value)):
                raise ct.WinError(ct.get_last_error())
            stack.callback(api["free"], value)
            return ct.string_at(value, api["sid_length"](value))

        admin, system, service = (sid(value) for value in ("S-1-5-32-544", "S-1-5-18", api["OPERATOR_SID"]))
        owned = ct.string_at(owner, api["sid_length"](owner))
        need(owned in (admin, system) and sorted(api["aces"](acl)) ==
             sorted([(0,3,0x1f01ff,admin), (0,3,0x1f01ff,system), (0,3,0x1200a9,service)]),
             "DECAM_SCM_DELIVERY_PROTECTION")


def exclusive_write(path, data):
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def publish(root, handoff, job, *, fence, verify, check_record):
    """Atomically publish a new Windows directory. Never replace a visible request."""
    target = root / "requests"
    fence()
    need(not os.path.lexists(target), "DECAM_SCM_DELIVERY_EXISTS")
    pending = Path(tempfile.mkdtemp(prefix=".r5-request-", dir=root))
    try:
        job_path = pending / "job.json"
        handoff_path = pending / "handoff.json"
        exclusive_write(job_path, job)
        exclusive_write(handoff_path, handoff)
        before = check_record(job_path, len(job)), check_record(handoff_path, len(handoff))
        need((before[0][0], before[1][0]) == (job, handoff), "DECAM_SCM_DELIVERY_STAGING")
        verified = verify(job_path)
        fence()
        need((check_record(job_path, len(job)), check_record(handoff_path, len(handoff))) == before,
             "DECAM_SCM_DELIVERY_INPUT_DRIFT")
        # On Windows this refuses any existing destination and keeps both records in the same rename.
        pending.rename(target)
    except Exception:
        if pending.is_dir():
            for leaf in ("job.json", "handoff.json"):
                (pending/leaf).unlink(missing_ok=True)
            pending.rmdir()
        raise
    fence()
    need(check_record(target/"job.json", len(job))[0] == job and
         check_record(target/"handoff.json", len(handoff))[0] == handoff, "DECAM_SCM_DELIVERY_READBACK")
    return verified


def protected_deliver(job_file, handoff_file, gh):
    need(os.name == "nt" and socket.gethostname().casefold() == "dsg-shared"
         and ct.windll.shell32.IsUserAnAdmin() and Path(sys.executable) == PYTHON,
         "DECAM_SCM_DELIVERY_ADMIN_CONTEXT")
    read(PYTHON, PYTHON_PIN)
    read(gh, GH_PIN)
    read(ATTEST, ATTEST_PIN)
    read(ROOT.parent / "BKL046-MARS-DECam-Identita-V4-20261210/verifica.cjs", "e907f9f751b3afd90854234105fbd119e87f3124f78b16d17c61cd711015bfd7")
    environment = {key: value for key, value in os.environ.items()
                   if not key.upper().startswith("NODE_") and key.upper() != "GH_HOST"}
    environment["GH_HOST"] = "github.com"
    result = subprocess.run([PYTHON, "-I", "-S", "-B", ATTEST, gh], capture_output=True, timeout=35, env=environment)
    need(result.returncode == 0, "DECAM_SCM_DELIVERY_ATTESTATION_SOURCE")
    attested = json.loads(result.stdout)
    need(attested["status"] == "ATTESTED", "DECAM_SCM_DELIVERY_ATTESTATION_PENDING")
    with retained(INSTALLATION) as (directory, fence):
        raw = read(INSTALLATION/"manifest-installazione.json", INSTALLATION_PIN)
        manifest = json.loads(raw)
        pins = {row["file"]: row["sha256"] for row in manifest["files"]}
        for name in ("dispatcher.py", "controllo.py", "verifica-richiesta.cjs", "accesso.py", "reciproco.py"):
            read(INSTALLATION/name, pins[name])
        read(INSTALLATION/"accesso.py", ACCESS_PIN)
        api = runpy.run_path(str(INSTALLATION/"accesso.py"))
        check_acl(api, directory)
        control = runpy.run_path(str(INSTALLATION/"controllo.py"))
        dispatcher = runpy.run_path(str(INSTALLATION/"dispatcher.py"))
        runtime = INSTALLATION / "runtime"
        control["load_manifest"](runtime)
        job, _ = control["stable"](job_file, 98304)
        handoff, _ = control["stable"](handoff_file, 32768)
        envelope = json.loads(job,object_pairs_hook=control["unique"])
        need(envelope["trustObservation"] == attested, "DECAM_SCM_DELIVERY_ATTESTATION_DRIFT")
        live = dispatcher["check_handoff"](json.loads(handoff,object_pairs_hook=control["unique"]))
        lease_module = dispatcher["load"](runtime / dispatcher["LEASE"], dispatcher["LEASE_PIN"])
        with lease_module["canonical_lease"](scope=live["scope"], fd3=live["fd3"],
                caller_pid=live["callerPid"], caller_filetime=live["callerFiletime"]) as observe:
            baseline = observe()
            def verify(job_path):
                candidate = control["verify"](runtime, job_path, digest(job), read_lease=observe,
                    acquisition_sha256=live["acquisitionSha256"], handoff_sha256=digest(handoff),
                    dispatcher_sha256=pins["dispatcher.py"])
                need(observe() == baseline, "DECAM_SCM_DELIVERY_LEASE_DRIFT")
                return candidate["job"]
            signed = publish(INSTALLATION, handoff, job, fence=fence, verify=verify, check_record=control["stable"])
            need(observe() == baseline, "DECAM_SCM_DELIVERY_LEASE_DRIFT")
        command = dispatcher["image_path"](digest(job), digest(handoff))
        return {"dispatcherSha256": pins["dispatcher.py"], "jobFileSha256": digest(job),
                "signedJobSha256": signed["jobSha256"], "handoffSha256": digest(handoff),
                "scmImagePathSha256": digest(command.encode("utf-8")), "serviceStarted": False}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("job", "handoff", "gh"):
        cli.add_argument(name, type=Path)
    inputs = cli.parse_args()
    print(json.dumps(protected_deliver(inputs.job, inputs.handoff, inputs.gh), sort_keys=True))
