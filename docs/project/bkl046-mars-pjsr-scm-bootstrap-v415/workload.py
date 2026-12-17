"""One-shot key custody workload for an already provisioned Windows service."""
from base64 import b64encode
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


HERE = Path(__file__).parent
CONTROL = Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
SERVICE_SID = "S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139"
ADMINS, SYSTEM = "S-1-5-32-544", "S-1-5-18"
BOOTSTRAP_PIN = "b5502e9b3506488ed86812df6700b33265a2ff57b42b28365e0895be5860cd05"
ACCESS_PIN = "541106cff25051bff0ccc446f462f176d72a1e797633174cc3d32fc4a8f84124"
NODE_PIN = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
HEX = re.compile(r"[a-f0-9]{64}")
kernel = ct.WinDLL("kernel32", use_last_error=True)
security = ct.WinDLL("advapi32", use_last_error=True)
P = ct.c_void_p
PP = ct.POINTER(P)


class AclHeader(ct.Structure):
    _fields_ = [("revision", w.BYTE), ("sbz1", w.BYTE), ("size", w.WORD),
                ("count", w.WORD), ("sbz2", w.WORD)]


class AcePrefix(ct.Structure):
    _fields_ = [("type", w.BYTE), ("flags", w.BYTE), ("size", w.WORD), ("mask", w.DWORD)]


for dll, name, args, rest in (
    (kernel, "CreateFileW", [w.LPCWSTR, w.DWORD, w.DWORD, P, w.DWORD, w.DWORD, w.HANDLE], w.HANDLE),
    (kernel, "CloseHandle", [w.HANDLE], w.BOOL),
    (kernel, "LocalFree", [P], P),
    (security, "GetSecurityInfo", [w.HANDLE, w.DWORD, w.DWORD, PP, PP, PP, PP, PP], w.DWORD),
    (security, "GetSecurityDescriptorControl", [P, ct.POINTER(w.WORD), ct.POINTER(w.DWORD)], w.BOOL),
    (security, "GetAce", [P, w.DWORD, PP], w.BOOL),
):
    function = getattr(dll, name)
    function.argtypes, function.restype = args, rest


def need(value, message):
    if not value:
        raise ValueError(message)


def object_id(path, directory):
    row = path.lstat()
    correct_kind = stat.S_ISDIR(row.st_mode) if directory else stat.S_ISREG(row.st_mode) and row.st_nlink == 1
    need(correct_kind and not row.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
         and path.resolve(strict=True) == path, "PJSR_BOOTSTRAP_OBJECT_TYPE")
    return (row.st_dev, row.st_ino, row.st_birthtime_ns)


def pinned(path, expected, limit):
    ident = object_id(path, False)
    first = path.stat()
    need(0 < first.st_size <= limit, "PJSR_BOOTSTRAP_LIMIT")
    raw = path.read_bytes()
    after = path.stat()
    need(ident == object_id(path, False) and first.st_mtime_ns == after.st_mtime_ns
         and len(raw) == first.st_size == after.st_size and sha256(raw).hexdigest() == expected,
         "PJSR_BOOTSTRAP_PIN")
    return raw


@contextmanager
def hold(path, directory):
    before = object_id(path, directory)
    flags = 0x02200000 if directory else 0x00200000
    handle = kernel.CreateFileW(str(path), 0x20001, 3, None, 3, flags, None)
    if handle == P(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        need(before == object_id(path, directory), "PJSR_BOOTSTRAP_OBJECT_DRIFT")
        yield handle
        need(before == object_id(path, directory), "PJSR_BOOTSTRAP_OBJECT_DRIFT")
    finally:
        kernel.CloseHandle(handle)


def descriptor(handle, sid_text):
    owner, dacl, sd = P(), P(), P()
    error = security.GetSecurityInfo(handle, 1, 5, ct.byref(owner), None, ct.byref(dacl), None, ct.byref(sd))
    if error:
        raise ct.WinError(error)
    try:
        need(owner.value and dacl.value and sd.value, "PJSR_BOOTSTRAP_NULL_DACL")
        control, revision = w.WORD(), w.DWORD()
        if not security.GetSecurityDescriptorControl(sd, ct.byref(control), ct.byref(revision)):
            raise ct.WinError(ct.get_last_error())
        count = AclHeader.from_address(dacl.value).count
        need(count <= 64, "PJSR_BOOTSTRAP_ACL_SIZE")
        entries = []
        for i in range(count):
            ace = P()
            if not security.GetAce(dacl, i, ct.byref(ace)):
                raise ct.WinError(ct.get_last_error())
            prefix = AcePrefix.from_address(ace.value)
            need(prefix.type == 0 and prefix.size >= ct.sizeof(AcePrefix) + 8, "PJSR_BOOTSTRAP_ACE")
            entries.append((sid_text(ace.value + ct.sizeof(AcePrefix)), prefix.flags, prefix.mask))
        return {"owner": sid_text(owner), "protected": bool(control.value & 0x1000), "entries": sorted(entries)}
    finally:
        kernel.LocalFree(sd)


def verify_acl(view, directory):
    flags = 3 if directory else 16
    expected = sorted(((ADMINS, flags, 0x1f01ff), (SYSTEM, flags, 0x1f01ff), (SERVICE_SID, flags, 0x1301bf)))
    owners = {ADMINS} if directory else {ADMINS, SERVICE_SID}
    need(view["owner"] in owners and view["protected"] is directory and view["entries"] == expected,
         "PJSR_BOOTSTRAP_ACL_SCOPE")


def verify_registry(access, policy):
    state = access["read_state"](policy["registryDirectoryIdentity"])
    need(state == {"readable": True, "activePresent": True, "activeSha256": policy["activeSha256"]},
         "PJSR_BOOTSTRAP_R4_STATE")
    matrix = access["probe_matrix"]()
    need(set(matrix) == {"state", "coordinatorRoot", "projectRoot", "volumeRoot", "host.lock", "active.json"}
         and sum(map(len, matrix.values())) == 46 and access["writes_denied"](matrix), "PJSR_BOOTSTRAP_R4_RIGHTS")


def prepare(control, service_sid, policy_pin):
    need(HERE.resolve() == CONTROL/"service" and control == CONTROL and service_sid == SERVICE_SID,
         "PJSR_BOOTSTRAP_SERVICE_SCOPE")
    raw = pinned(CONTROL/"worker-config.json", policy_pin, 8192)
    policy = json.loads(raw)
    need(set(policy) == {"schema", "serviceSid", "registryDirectoryIdentity", "activeSha256"}
         and policy["schema"] == "BKL046_MARS_PJSR_BOOTSTRAP_POLICY_V1" and policy["serviceSid"] == SERVICE_SID
         and re.fullmatch(r"[0-9]+:[0-9]+:[0-9]+", policy["registryDirectoryIdentity"])
         and HEX.fullmatch(policy["activeSha256"]), "PJSR_BOOTSTRAP_POLICY")
    access_file = HERE/"r4_access.py"
    access = {}
    exec(compile(pinned(access_file, ACCESS_PIN, 32768), str(access_file), "exec"), access)
    access["verify_service_token"](SERVICE_SID)
    node = CONTROL/"runtime/node/node.exe"
    source = HERE/"bootstrap.cjs"
    pinned(node, NODE_PIN, 100000000)
    bootstrap = pinned(source, BOOTSTRAP_PIN, 32768)
    output = CONTROL/"bootstrap-output"
    execute = ("const M=require('node:module');const p=process.argv[1];const m=new M(p,module);"
               "m.filename=p;m._compile(Buffer.from(process.argv[2],'base64').toString('utf8'),p);"
               "const r=m.exports.initialize(process.argv[3],process.argv[4],process.argv[5]);"
               "process.stdout.write(JSON.stringify(r));")
    env = {key: value for key, value in os.environ.items()
           if not key.upper().startswith(("NODE_", "PYTHON")) and key.upper() != "PATH"}
    env["PATH"] = str(Path(os.environ["SystemRoot"])/"System32")

    def initialize(stop):
        with hold(output, True) as directory:
            verify_acl(descriptor(directory, access["sid_text"]), True)
            verify_registry(access, policy)
            need(not stop.is_set(), "PJSR_BOOTSTRAP_CANCELLED")
            args = [str(node), "-e", execute, str(source), b64encode(bootstrap).decode(), str(output),
                    sys.executable, SERVICE_SID]
            result = subprocess.run(args, capture_output=True, timeout=16, env=env, cwd=CONTROL,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            need(result.returncode == 0 and 0 < len(result.stdout) < 1024, "PJSR_BOOTSTRAP_CHILD")
            receipt = json.loads(result.stdout)
            need(set(receipt) == {"created", "publicSha256", "bundleSha256"} and type(receipt["created"]) is bool
                 and HEX.fullmatch(receipt["publicSha256"]) and HEX.fullmatch(receipt["bundleSha256"]),
                 "PJSR_BOOTSTRAP_CHILD_RECEIPT")
            bundle = output/"bootstrap.dpapi.json"
            with hold(bundle, False) as published:
                verify_acl(descriptor(published, access["sid_text"]), False)
                pinned(bundle, receipt["bundleSha256"], 50000)
            verify_acl(descriptor(directory, access["sid_text"]), True)
            verify_registry(access, policy)
        stop.set()

    return initialize
