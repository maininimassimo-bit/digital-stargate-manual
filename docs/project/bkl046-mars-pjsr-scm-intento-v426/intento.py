"""Exclusive administrative transition intent. No SCM or R4 writes."""
from contextlib import contextmanager
import ctypes as ct
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from socket import gethostname


HERE = Path(__file__).parent
ROOT = Path("C:/Program Files/DSG-MARS-PJSR-Transition")
ACL_PIN = "314a54abd340c3678ecb010d475739a77f8ce83fe31e42c1e5bbefc441a21ea5"
ACCESS_PIN = "541106cff25051bff0ccc446f462f176d72a1e797633174cc3d32fc4a8f84124"
ADMINS, SYSTEM = "S-1-5-32-544", "S-1-5-18"
MANIFEST_FIELDS = ("oldConfig", "newConfig", "oldManifest", "newManifest", "probeReceipt", "r4Active")
HEX = re.compile(r"[0-9a-f]{64}")
ATTEMPT = re.compile(r"[0-9a-f]{32}")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def component(path, pin):
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == pin, "PJSR_INTENT_DEPENDENCY")
    namespace = {"__file__": str(path), "__name__": "pjsr_intent_dependency"}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace


def acl_required(view, flags, protected):
    expected = sorted(((ADMINS, flags, 0x1f01ff), (SYSTEM, flags, 0x1f01ff)))
    need(view["owner"] == ADMINS and view["protected"] is protected and view["entries"] == expected,
         "PJSR_INTENT_ACL")


@contextmanager
def lock_existing(directory, acl, check):
    lock = directory/"transition.lock"
    identity = acl["object_id"](lock, False)
    kernel = acl["kernel"]
    handle = kernel.CreateFileW(str(lock), 0x20001, 0, None, 3, 0x00200000, None)
    if handle == ct.c_void_p(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        need(acl["object_id"](lock, False) == identity, "PJSR_INTENT_LOCK_DRIFT")
        check(handle)
        yield identity
        need(acl["object_id"](lock, False) == identity, "PJSR_INTENT_LOCK_DRIFT")
    finally:
        kernel.CloseHandle(handle)


def encoded(row):
    return (json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def record_data(plan):
    keys = {*MANIFEST_FIELDS, "attempt", "bootId", "protectedRootIdentity"}
    need(set(plan) == keys and all(isinstance(plan[k], str) and HEX.fullmatch(plan[k]) for k in MANIFEST_FIELDS)
         and isinstance(plan["attempt"], str) and ATTEMPT.fullmatch(plan["attempt"])
         and type(plan["bootId"]) is int and plan["bootId"] > 0
         and re.fullmatch(r"[0-9]+:[0-9]+:[0-9]+", plan["protectedRootIdentity"])
         and plan["oldConfig"] != plan["newConfig"] and plan["oldManifest"] != plan["newManifest"],
         "PJSR_INTENT_SCOPE")
    return encoded({"schema": "BKL046_MARS_PJSR_ADMIN_TRANSITION_INTENT_V1", "host": "DSG-SHARED",
                    "service": "DSGMarsPjsrIssuer", **plan})


def create(directory, plan):
    file = directory/"transition-intent.json"
    raw = record_data(plan)
    with file.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    need(file.read_bytes() == raw, "PJSR_INTENT_READBACK")
    return sha256(raw).hexdigest()


def readback(directory, plan, identity):
    file = directory/"transition-intent.json"
    expected = record_data(plan)
    first = identity(file, False)
    with file.open("rb") as stream:
        opened = stream.read(8193)
    need(len(opened) <= 8192 and identity(file, False) == first and expected == opened, "PJSR_INTENT_DRIFT")
    return sha256(opened).hexdigest()


@contextmanager
def administrative_scope():
    need(gethostname().upper() == "DSG-SHARED" and HERE.resolve() == ROOT, "PJSR_INTENT_HOST_SCOPE")
    acl = component(ROOT/"acl_bootstrap.py", ACL_PIN)
    access = component(ROOT/"r4_access.py", ACCESS_PIN)
    describe = lambda handle: acl["descriptor"](handle, access["sid_text"])
    with acl["hold"](ROOT, True) as directory:
        acl_required(describe(directory), 3, True)
        with lock_existing(ROOT, acl, lambda handle: acl_required(describe(handle), 0, True)):
            def publish(plan):
                actual = ":".join(map(str, acl["object_id"](ROOT, True)))
                need(plan["protectedRootIdentity"] == actual, "PJSR_INTENT_ROOT_PIN")
                pin = create(ROOT, plan)
                file = ROOT/"transition-intent.json"
                with acl["hold"](file, False) as handle:
                    acl_required(describe(handle), 16, False)
                    need(readback(ROOT, plan, acl["object_id"]) == pin, "PJSR_INTENT_READBACK")
                return pin
            yield publish
            acl_required(describe(directory), 3, True)
