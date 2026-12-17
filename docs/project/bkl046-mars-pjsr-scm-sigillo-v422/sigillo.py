"""Read back sealed custody under the actual broker token before permitting handoff."""
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import stat


HERE = Path(__file__).parent
CONTROL = Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
ADMINS, SYSTEM = "S-1-5-32-544", "S-1-5-18"
SERVICE = "S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139"
ACL_PIN = "314a54abd340c3678ecb010d475739a77f8ce83fe31e42c1e5bbefc441a21ea5"
RC_PIN = "6cd9ff98fb5abd59d3d83ed0ea502229af7d6f381c851f734388d8450bf095f5"
ACCESS_PIN = "541106cff25051bff0ccc446f462f176d72a1e797633174cc3d32fc4a8f84124"
FILE_RIGHTS = {"writeData": 2, "append": 4, "writeEa": 16, "writeAttributes": 256,
               "delete": 65536, "writeDac": 262144, "writeOwner": 524288}
DIR_RIGHTS = {**FILE_RIGHTS, "deleteChild": 64}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def component(path, pin):
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == pin, "PJSR_SEAL_DEPENDENCY_PIN")
    namespace = {"__file__": str(path), "__name__": "pjsr_seal_component"}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace


def acl_required(view, directory):
    flags = 3 if directory else 0
    expected = sorted(((ADMINS, flags, 0x1f01ff), (SYSTEM, flags, 0x1f01ff), (SERVICE, flags, 0x1200a9)))
    need(view["owner"] == ADMINS and view["protected"] is True and view["entries"] == expected,
         "PJSR_SEAL_ACL_SCOPE")


def rights(access, file, folder, ancestor, volume_parent):
    sample = {
        "sealedFile": {key: access(file, mask) for key, mask in FILE_RIGHTS.items()},
        "sealedFolder": {key: access(folder, mask) for key, mask in DIR_RIGHTS.items()},
        "controlDirectory": {"deleteChild": access(ancestor, 64)},
        "controlParent": {"deleteChild": access(volume_parent, 64)},
    }
    need(access(file, 1) == 0 and access(folder, 1) == 0, "PJSR_SEAL_READ_RIGHTS")
    results = [code for group in sample.values() for code in group.values()]
    need(all(type(code) is int and code == 5 for code in results), "PJSR_SEAL_EFFECTIVE_WRITE")
    return len(results)


def attest(raw, terminal, intent, observation, r4, check):
    data = json.loads(raw)
    need(data["schema"] == "BKL046_MARS_PJSR_BOOTSTRAP_KEY_V1" and data["serviceSid"] == SERVICE,
         "PJSR_SEAL_BOOTSTRAP_SCHEMA")
    pin = sha256(raw).hexdigest()
    result = check(terminal, intent, observation, pin, r4)
    need(data["publicSha256"] == result["publicSha256"], "PJSR_SEAL_PUBLIC_PIN")
    return result


@contextmanager
def freeze_file(path, acl):
    prior = acl["object_id"](path, False)
    kernel = acl["kernel"]
    # Read-only sharing prevents modification or replacement while the bytes are attested.
    handle = kernel.CreateFileW(str(path), 0x20001, 1, None, 3, 0x00200000, None)
    if handle == ct.c_void_p(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        need(prior == acl["object_id"](path, False), "PJSR_SEAL_IDENTITY_DRIFT")
        yield handle
        need(prior == acl["object_id"](path, False), "PJSR_SEAL_IDENTITY_DRIFT")
    finally:
        kernel.CloseHandle(handle)


def verify_sealed(control, sid, expected_pin, terminal, intent, observation, read_r4):
    need(HERE.resolve() == CONTROL/"service" and control == CONTROL and sid == SERVICE,
         "PJSR_SEAL_SERVICE_SCOPE")
    access = component(HERE/"r4_access.py", ACCESS_PIN)
    acl = component(HERE/"acl_bootstrap.py", ACL_PIN)
    receipt = component(HERE/"ricevuta.py", RC_PIN)
    access["verify_service_token"](SERVICE)
    folder = CONTROL/"sealed-material"
    file = folder/"bootstrap.dpapi.json"
    with acl["hold"](CONTROL, True), acl["hold"](folder, True) as directory:
        identity = acl["object_id"](file, False)
        with freeze_file(file, acl) as frozen:
            before = (acl["descriptor"](directory, access["sid_text"]), acl["descriptor"](frozen, access["sid_text"]))
            acl_required(before[0], True)
            acl_required(before[1], False)
            blob = acl["pinned"](file, expected_pin, 50000)
            before_r4 = read_r4()
            checked = attest(blob, terminal, intent, observation, before_r4, receipt["verify"])
        # Probe the file once its read-only sharing handle is released. A sharing violation
        # on any path is an error, not evidence of access denial.
        probe_count = rights(access["access_code"], file, folder, CONTROL, CONTROL.parent)
        with freeze_file(file, acl) as frozen:
            after = (acl["descriptor"](directory, access["sid_text"]), acl["descriptor"](frozen, access["sid_text"]))
            need(acl["object_id"](file, False) == identity and after == before
                 and acl["pinned"](file, expected_pin, 50000) == blob and read_r4() == before_r4,
                 "PJSR_SEAL_READBACK_DRIFT")
    return {**checked, "schema": "BKL046_MARS_PJSR_SEALED_CUSTODY_RESULT_V1",
            "effectiveModifyChecksDenied": probe_count}
