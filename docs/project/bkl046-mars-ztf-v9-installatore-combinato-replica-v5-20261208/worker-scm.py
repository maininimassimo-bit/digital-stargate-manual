"""One-shot SCM worker for the isolated BKL-046 R3 signing qualification."""
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import csv
import ctypes
from ctypes import wintypes
import io
import json
import msvcrt
import os
import re
import subprocess
import sys

RUNTIME = Path("C:/Program Files/DSG-MARS-v12-Signer")
LAB = Path("C:/Program Files/DSG-MARS-ZTF-R3-Lab")
NODE = RUNTIME / "node.exe"
PYTHON = RUNTIME / "python/python.exe"
SCM = RUNTIME / "service_scm.py"
PIN = re.compile(r"[a-f0-9]{64}")
ROLES = {"arb": "Arb", "rq": "Rq", "deployment": "Dep", "operator": "Op"}
INPUTS = {"policy.json", "trust.json", "subject.json", "comment.json", "arb-decision.json", "rq-decision.json"}
COMMISSION_PIN = "6df56005de8739e9824c06b285503b00c8a2712874dc8d0bd118b9a0b69001f0"
PINNED_RUNTIME = {
    NODE: "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484",
    PYTHON: "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d",
    SCM: "853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332",
}
MODULES = {
    "prepara-ricevute.cjs": "604e839ac1166a0c696c0e4ede135d401b977007d8acbc5ffbc30bd546eab825",
    "firma-vincolata.cjs": "dbbad140991c95ecc982c477d34b3aa3d22b09e38104898bba578679a62e07ab",
    "pubblica-ricevuta.cjs": "1f9deb38cc4bd4b5bf1d1aef33e97b254e085604128515facacd7445a450a72c",
    "adattatore-firma.cjs": "ad130051ed289e9a98b5013950e87a60ad884bd4509f9112bd107e471e85914a",
    "custodia-dpapi.cjs": "fd3654e63bc964d68af9db2d2024a4a37bb6de9a087b864d146b6f569ab2f9fc",
    "servizio-firma.cjs": "7ebc2c4e6359b4cade6e03ba4e1ae7785033bc1c8a3bb9f159ed395e9ea54ab4",
    "esegui-firma.cjs": "58b4e07fb70fa7e4ff0a623ce6880fa72f6ee6a27ff9efb01759262853303d38",
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def parse_launch(args):
    need(len(args) == 6, "ZTF_SCM_ARGUMENTS")
    role, nonce, service, sid, phase, descriptor_pin = args
    need(phase in ("enroll", "sign"), "ZTF_SCM_PHASE")
    need(role in ROLES and re.fullmatch(r"[a-f0-9]{24}", nonce) is not None, "ZTF_SCM_SCOPE")
    need(service == "DSGZtfR3" + ROLES[role] + nonce, "ZTF_SCM_SERVICE_NAME")
    need(re.fullmatch(r"S-1-5-80(?:-[0-9]{1,10}){5}", sid) is not None
         and PIN.fullmatch(descriptor_pin) is not None, "ZTF_SCM_ARGUMENT_PIN")
    return role, nonce, service, sid, phase, descriptor_pin


def decode_descriptor(raw, pin, role, nonce):
    need(0 < len(raw) <= 65536 and sha256(raw).hexdigest() == pin, "ZTF_SCM_BUNDLE_PIN")
    value = json.loads(raw)
    expected_root = LAB / nonce
    need(value["schema"] == "ZTF_ORIENTATION_WINDOWS_ISSUER_V1" and value["role"] == role and
         Path(value["outputRoot"]) == expected_root / "out" and
         Path(value["vaultBlob"]) == expected_root / "custody" / role / "fixture.dpapi",
         "ZTF_SCM_LAB_DESCRIPTOR")
    inputs = value["inputSha256"]
    need(set(inputs) == INPUTS and all(isinstance(pin, str) and PIN.fullmatch(pin) for pin in inputs.values()),
         "ZTF_SCM_INPUT_PINS")
    return inputs


def verify_identity(system, options, expected_sid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.ProcessIdToSessionId.argtypes = [wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    advapi.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    advapi.IsTokenRestricted.argtypes = [wintypes.HANDLE]
    session = wintypes.DWORD()
    if not kernel.ProcessIdToSessionId(os.getpid(), ctypes.byref(session)):
        raise ctypes.WinError(ctypes.get_last_error())
    need(session.value == 0, "ZTF_SCM_SESSION")
    token = wintypes.HANDLE()
    if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), 8, ctypes.byref(token)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        need(bool(advapi.IsTokenRestricted(token)), "ZTF_SCM_RESTRICTED_TOKEN")
    finally:
        kernel.CloseHandle(token)
    output = subprocess.run([str(system / "whoami.exe"), "/user", "/fo", "csv", "/nh"],
                            capture_output=True, check=True, timeout=10, **options)
    rows = list(csv.reader(io.StringIO(output.stdout.decode("ascii"))))
    need(not output.stderr and len(rows) == 1 and len(rows[0]) == 2 and rows[0][1] == expected_sid,
         "ZTF_SCM_IDENTITY")


def hold_original(stack, filename, *, directory=False):
    """Keep an ordinary protected object on a handle that denies replacement."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    open_file = kernel.CreateFileW
    open_file.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                          wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    open_file.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = open_file(str(filename), 0x80 if directory else 0x80000000,
                       3 if directory else 1, None, 3,
                       0x02200000 if directory else 0x00200080, None)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    if directory:
        stack.callback(kernel.CloseHandle, handle)
        attributes = filename.lstat().st_file_attributes
        need(attributes & 16 and not attributes & 1024, "ZTF_SCM_DIRECTORY")
        return None
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        kernel.CloseHandle(handle)
        raise
    stream = stack.enter_context(os.fdopen(fd, "rb"))
    info = os.fstat(fd)
    need(info.st_nlink == 1 and not info.st_file_attributes & 1024 and info.st_size > 0, "ZTF_SCM_FILE")
    return stream


def get_pinned(stack, filename, pin, *, retain=False):
    stream = hold_original(stack, filename)
    if not retain:
        need(sha256(stream.read()).hexdigest() == pin, "ZTF_SCM_HELD_PIN")
        return None
    raw = stream.read(65537)
    need(len(raw) <= 65536 and sha256(raw).hexdigest() == pin, "ZTF_SCM_HELD_PIN")
    return raw


def entry(args):
    role, nonce, service, sid, phase, descriptor_pin = parse_launch(args)
    source = globals().get("SEALED_SCM_WORKER")
    folder = LAB / nonce
    bundle = folder / "roles" / role
    need(os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED" and Path(sys.executable) == PYTHON and
         Path(__file__) == folder / "worker-scm.py" and isinstance(source, bytes), "ZTF_SCM_PROTECTED_ENTRY")
    system = Path(os.environ["SystemRoot"]) / "System32"
    options = dict(env={"SystemRoot": str(system.parent), "WINDIR": str(system.parent)},
                   creationflags=subprocess.CREATE_NO_WINDOW)

    with ExitStack() as stack:
        for directory in (LAB.parent, LAB, folder, folder / "roles", bundle, RUNTIME, PYTHON.parent):
            hold_original(stack, directory, directory=True)
        worker = get_pinned(stack, Path(__file__), sha256(source).hexdigest(), retain=True)
        need(worker == source, "ZTF_SCM_WORKER_DRIFT")
        scm_raw = get_pinned(stack, SCM, PINNED_RUNTIME[SCM], retain=True)
        scm = {"__name__": "pinned_service_scm", "__file__": str(SCM)}
        exec(compile(scm_raw, str(SCM), "exec"), scm)
        scm["NAME"] = service

        def prepare():
            verify_identity(system, options, sid)
            for runtime in (NODE, PYTHON):
                get_pinned(stack, runtime, PINNED_RUNTIME[runtime])
            if phase == "enroll":
                source = folder / "commissiona-fixture.cjs"
                need(descriptor_pin == COMMISSION_PIN, "ZTF_SCM_ENROLL_PIN")
                get_pinned(stack, source, COMMISSION_PIN)
                for target in (folder / "custody", folder / "custody" / role, folder / "out", folder / "out" / role):
                    hold_original(stack, target, directory=True)

                def enroll(stop):
                    try:
                        if not stop.is_set():
                            command = [str(NODE), str(source), role, nonce, service]
                            run = subprocess.run(command, capture_output=True, timeout=25, **options)
                            need(run.returncode == 0 and not run.stdout and not run.stderr,
                                 "ZTF_SCM_ENROLL_RESULT")
                    finally:
                        stop.set()
                return enroll
            for name, pin in MODULES.items():
                get_pinned(stack, folder / name, pin)
            raw = get_pinned(stack, bundle / "worker.json", descriptor_pin, retain=True)
            for name, pin in decode_descriptor(raw, descriptor_pin, role, nonce).items():
                get_pinned(stack, bundle / name, pin)

            def work(stop):
                try:
                    if stop.is_set():
                        return
                    command = [str(NODE), str(folder / "esegui-firma.cjs"), role, str(bundle), descriptor_pin]
                    run = subprocess.run(command, capture_output=True, timeout=25, **options)
                    need(run.returncode == 0 and not run.stderr and 0 < len(run.stdout) <= 4096,
                         "ZTF_SCM_SIGNER_RESULT")
                    result = json.loads(run.stdout)
                    need(result["role"] == role and result["status"] in ("PUBLISHED", "EXISTING") and
                         PIN.fullmatch(result["batchSha256"]) and PIN.fullmatch(result["receiptSha256"]),
                         "ZTF_SCM_RECEIPT_RESULT")
                finally:
                    stop.set()
            return work

        return scm["dispatch"](prepare)


if __name__ == "__main__":
    raise SystemExit(entry(sys.argv[1:]))
