"""Protected entry point for the one-shot commissioning test only."""
import base64
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import re
from socket import gethostname
import subprocess


ROOT = Path("C:/Program Files/DSG-MARS-PJSR-Transition")
CONTROL = Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
SYSTEM = Path("C:/Windows/System32")
VERIFIER = "3ae99592fce7b6b947cba5fa0c888389f2ed40ca0d4b2f40e082cb52d9721949"
PINS = {
    "ricevuta_osservata": "c8d6a125747256caa4f331e7db97ee9671a17b18473fc44fc78a6b88355bc685",
    "preosservazione": "60ba5e43e08057c1869d189e0db6df9d03fda44d8fb431a9d6cabed9e09e82f9",
    "lega": "c885ef5a73affff047a0abe2741df7012497c70c8c28e36ee3642ca01a5990f8",
    "intento": "a795f1ed23aded300e74980f9e7212b1b9d126f646a75a50be69b803d530e996",
    "custodia_r4": "35f7dadbd0c18d6f3ff0c384e5c35a6c0abc3a8fcf5354cc379d74e23a9c3de0",
    "acl_bootstrap": "314a54abd340c3678ecb010d475739a77f8ce83fe31e42c1e5bbefc441a21ea5",
    "r4_access": "541106cff25051bff0ccc446f462f176d72a1e797633174cc3d32fc4a8f84124",
    "ricevuta": "6cd9ff98fb5abd59d3d83ed0ea502229af7d6f381c851f734388d8450bf095f5",
}
security = ct.WinDLL("advapi32", use_last_error=True)
kernel = ct.WinDLL("kernel32", use_last_error=True)
shell = ct.WinDLL("shell32", use_last_error=True)


class Attributes(ct.Structure):
    _fields_ = [("length", w.DWORD), ("descriptor", ct.c_void_p), ("inherit", w.BOOL)]


security.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [w.LPCWSTR, w.DWORD, ct.POINTER(ct.c_void_p), ct.POINTER(w.ULONG)]
security.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = w.BOOL
kernel.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ct.POINTER(Attributes), w.DWORD, w.DWORD, w.HANDLE]
kernel.CreateFileW.restype = w.HANDLE
kernel.LocalFree.argtypes = [ct.c_void_p]
kernel.LocalFree.restype = ct.c_void_p
kernel.CloseHandle.argtypes = [w.HANDLE]
kernel.CloseHandle.restype = w.BOOL
shell.IsUserAnAdmin.argtypes = []
shell.IsUserAnAdmin.restype = w.BOOL


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def component(name, pin):
    path = ROOT / (name+".py")
    data = path.read_bytes()
    need(sha256(data).hexdigest() == pin, "PJSR_ONE_RUN_COMPONENT_PIN")
    ns = {"__file__": str(path), "__name__": "pjsr_protected_component"}
    exec(compile(data, str(path), "exec"), ns)
    return ns


def create_admin_file(path):
    need(path.parent == ROOT and path.name in ("probe-dispatch.json", "probe-terminal.json"),
         "PJSR_ONE_RUN_PROTECTED_FILE_SCOPE")
    sd = ct.c_void_p()
    if not security.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            "O:BAD:P(A;;FA;;;BA)(A;;FA;;;SY)", 1, ct.byref(sd), None):
        raise ct.WinError(ct.get_last_error())
    attrs = Attributes(ct.sizeof(Attributes), sd, False)
    try:
        # WRITE_THROUGH, CREATE_NEW, no sharing.
        handle = kernel.CreateFileW(str(path), 0x40000000, 0, ct.byref(attrs), 1, 0x80000080, None)
        if handle == ct.c_void_p(-1).value:
            raise ct.WinError(ct.get_last_error())
    finally:
        kernel.LocalFree(sd)
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_WRONLY | os.O_BINARY)
    except OSError:
        kernel.CloseHandle(handle)
        raise
    return os.fdopen(fd, "wb")


def verify_after(earliest):
    need(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{7}Z", earliest),
         "PJSR_ONE_RUN_STAMP")
    command = r"""
$ErrorActionPreference='Stop'
try {
    $b=[IO.File]::ReadAllBytes('C:\Program Files\DSG-MARS-PJSR-Transition\verifica-sonda.ps1')
    $s=[Security.Cryptography.SHA256]::Create()
    try { $h=[BitConverter]::ToString($s.ComputeHash($b)).Replace('-','').ToLowerInvariant() }
    finally { $s.Dispose() }
    if ($h -cne 'VERIFIER_PIN') { throw 'PJSR_ONE_RUN_INDEPENDENT_VERIFIER_PIN' }
    $script=[scriptblock]::Create([Text.UTF8Encoding]::new($false,$true).GetString($b))
    & $script -Mode After -EarliestUtc 'VERIFIED_STAMP'
    exit 0
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
""".replace("VERIFIER_PIN", VERIFIER).replace("VERIFIED_STAMP", earliest)
    encoded = base64.b64encode(command.encode("utf-16le")).decode("ascii")
    response = subprocess.run([str(SYSTEM/"WindowsPowerShell/v1.0/powershell.exe"), "-NoProfile",
                               "-NonInteractive", "-EncodedCommand", encoded],
                              capture_output=True, check=True, timeout=60)
    return json.loads(response.stdout)


def main():
    need(gethostname().upper() == "DSG-SHARED" and Path(__file__).parent.resolve() == ROOT
         and shell.IsUserAnAdmin(), "PJSR_ONE_RUN_PROTECTED_ADMIN")
    libs = {name: component(name, pin) for name, pin in PINS.items()}
    files, acl, access = (libs[key] for key in ("custodia_r4", "acl_bootstrap", "r4_access"))
    scope = libs["intento"]
    describe = lambda handle: acl["descriptor"](handle, access["sid_text"])
    binder = libs["lega"]
    launch = libs["preosservazione"]
    boot_id = libs["ricevuta"]["current_process"]()["bootId"]

    def read_admin_file(path):
        with files["hold"](path, False, 0x80000000, 1) as (handle, _):
            scope["acl_required"](describe(handle), 0, True)
            raw, _ = binder["bounded_file"](path, 8192)
            return raw

    def dispatch():
        subprocess.run([str(SYSTEM/"sc.exe"), "start", binder["SERVICE"]],
                       capture_output=True, check=True, timeout=15)

    with files["hold"](ROOT, True, 0x20001, 3) as (directory, _):
        scope["acl_required"](describe(directory), 3, True)
        with scope["lock_existing"](ROOT, acl, lambda handle: scope["acl_required"](describe(handle), 0, True)):
            with files["hold"](CONTROL, True, 0x20001, 3):
                with files["hold"](CONTROL/"start-intent.json", False, 0x80000000, 1):
                    result = libs["ricevuta_osservata"]["run"](
                        CONTROL, ROOT, binder=binder, runner=launch["run_once"], watch=launch["protected_watch"],
                        dispatch=dispatch, after=verify_after, create_file=create_admin_file,
                        read_file=read_admin_file, boot_id=boot_id)
        scope["acl_required"](describe(directory), 3, True)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()

