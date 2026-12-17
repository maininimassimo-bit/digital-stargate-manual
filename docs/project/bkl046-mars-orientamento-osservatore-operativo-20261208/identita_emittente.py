"""Attribute the local issuer pipe to the exact attested Windows service process."""
from contextlib import contextmanager, ExitStack
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
from pathlib import Path
import re
from time import monotonic, sleep

from conferma import PIN, require
from fonte_r4 import ProcessWitness, kernel

SCM = ct.WinDLL("advapi32", use_last_error=True)
SERVICE = "DSGMarsV13Operator"
RUNTIME = Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")


class Configuration(ct.Structure):
    _fields_ = [("serviceType", w.DWORD), ("startType", w.DWORD), ("errorControl", w.DWORD),
                ("image", w.LPWSTR), ("group", w.LPWSTR), ("tag", w.DWORD),
                ("dependencies", w.LPWSTR), ("account", w.LPWSTR), ("display", w.LPWSTR)]


class Status(ct.Structure):
    _fields_ = [(name, w.DWORD) for name in ("serviceType", "state", "controls", "winError",
                "serviceError", "checkpoint", "waitHint", "pid", "flags")]


def _signature(library, name, args, restype):
    function = getattr(library, name)
    function.argtypes, function.restype = args, restype
    return function


manager = _signature(SCM, "OpenSCManagerW", [w.LPCWSTR,w.LPCWSTR,w.DWORD], w.HANDLE)
service = _signature(SCM, "OpenServiceW", [w.HANDLE,w.LPCWSTR,w.DWORD], w.HANDLE)
close = _signature(SCM, "CloseServiceHandle", [w.HANDLE], w.BOOL)
configuration = _signature(SCM, "QueryServiceConfigW",
                           [w.HANDLE,ct.c_void_p,w.DWORD,ct.POINTER(w.DWORD)], w.BOOL)
status = _signature(SCM, "QueryServiceStatusEx",
                    [w.HANDLE,w.DWORD,ct.c_void_p,w.DWORD,ct.POINTER(w.DWORD)], w.BOOL)
process_image = _signature(kernel, "QueryFullProcessImageNameW",
                           [w.HANDLE,w.DWORD,w.LPWSTR,ct.POINTER(w.DWORD)], w.BOOL)
wait_pipe = _signature(kernel, "WaitNamedPipeW", [w.LPCWSTR,w.DWORD], w.BOOL)


@contextmanager
def _opened(name, access=5):
    with ExitStack() as stack:
        h_manager = manager(None, None, 1)
        if not h_manager:
            raise ct.WinError(ct.get_last_error())
        stack.callback(close, h_manager)
        h_service = service(h_manager, name, access)
        if not h_service:
            raise ct.WinError(ct.get_last_error())
        stack.callback(close, h_service)
        yield h_service


def _configuration(service_handle, name, expected):
    size = w.DWORD()
    configuration(service_handle, None, 0, ct.byref(size))
    require(ct.get_last_error() == 122 and 0 < size.value <= 65536, "ZTF_ISSUER_SCM_CONFIG_SIZE")
    raw = ct.create_string_buffer(size.value)
    if not configuration(service_handle, raw, size.value, ct.byref(size)):
        raise ct.WinError(ct.get_last_error())
    config = ct.cast(raw, ct.POINTER(Configuration)).contents
    require(config.image and config.account and config.serviceType == 16 and config.startType == 3 and
            config.account.casefold() == ("NT SERVICE\\" + name).casefold() and
            sha256(config.image.encode("utf-8")).hexdigest() == expected, "ZTF_ISSUER_SCM_CONFIG")


def _status(service_handle):
    value, size = Status(), w.DWORD()
    if not status(service_handle, 0, ct.byref(value), ct.sizeof(value), ct.byref(size)):
        raise ct.WinError(ct.get_last_error())
    require(value.serviceType == 16, "ZTF_ISSUER_SCM_TYPE")
    return value


@contextmanager
def _process(pid):
    handle = kernel.OpenProcess(0x101000, False, pid)
    if not handle:
        raise ct.WinError(ct.get_last_error())
    try:
        clocks = [w.FILETIME() for _ in range(4)]
        session = w.DWORD()
        image = ct.create_unicode_buffer(32768)
        size = w.DWORD(len(image))
        if not (kernel.GetProcessTimes(handle, *(ct.byref(it) for it in clocks)) and
                kernel.ProcessIdToSessionId(pid, ct.byref(session)) and
                process_image(handle, 0, image, ct.byref(size))):
            raise ct.WinError(ct.get_last_error())
        require(session.value == 0 and Path(image.value) == RUNTIME and
                kernel.WaitForSingleObject(handle, 0) == 258, "ZTF_ISSUER_SCM_PROCESS")
        created = clocks[0].dwHighDateTime << 32 | clocks[0].dwLowDateTime
        witness = ProcessWitness(pid, created, 0)
        try:
            yield witness
        finally:
            witness.close()
    finally:
        kernel.CloseHandle(handle)


@contextmanager
def hold_service_peer(name, *, image_sha256, address, live, seconds):
    require((name == SERVICE or re.fullmatch(r"DsgZtfSondaLab[a-f0-9]{12}", name)) and
            PIN.fullmatch(image_sha256) and 0 < seconds <= 15 and
            (address is None or re.fullmatch(r"\\\\\.\\pipe\\BKL046-MARS-PIPE-[a-f0-9]{32}", address)),
            "ZTF_ISSUER_SCM_SCOPE")
    deadline = monotonic() + seconds
    with _opened(name) as handle:
        _configuration(handle, name, image_sha256)
        with ExitStack() as stack:
            while True:
                require(live() is True and monotonic() < deadline, "ZTF_ISSUER_SCM_WAIT")
                current = _status(handle)
                require(current.state in ((1,2,4) if address is None else (2,4)), "ZTF_ISSUER_SCM_NOT_RUNNING")
                if current.state == 4 and address is not None and not wait_pipe(address, 100):
                    if ct.get_last_error() not in (2, 121, 231):
                        raise ct.WinError(ct.get_last_error())
                    sleep(.05)
                    continue
                if current.state == 4:
                    require(current.pid > 0, "ZTF_ISSUER_SCM_PROCESS")
                    try:
                        witness = stack.enter_context(_process(current.pid))
                        break
                    except OSError as exc:
                        if address is not None or exc.winerror != 5:
                            raise
                sleep(.05)
            def check():
                _configuration(handle, name, image_sha256)
                actual = _status(handle)
                witness.check()
                require(actual.state == 4 and actual.pid == witness.pid and live() is True,
                        "ZTF_ISSUER_SCM_DRIFT")
                return True
            check()
            yield witness, check


@contextmanager
def open_issuer(address, *, image_sha256, live, seconds=10):
    from canale_firmatario_sonda import IssuerChannel
    with hold_service_peer(SERVICE,image_sha256=image_sha256,address=address,live=live,seconds=seconds) as (issuer, check):
        with IssuerChannel(address,issuer=issuer,check=check) as channel:
            yield channel


start = _signature(SCM, "StartServiceW", [w.HANDLE,w.DWORD,ct.c_void_p], w.BOOL)


def _start_service_once(name, image_sha256):
    require(PIN.fullmatch(image_sha256), "ZTF_ISSUER_SCM_SCOPE")
    with _opened(name, access=0x15) as handle:
        _configuration(handle, name, image_sha256)
        before = _status(handle)
        require(before.state == 1 and not before.pid, "ZTF_ISSUER_SCM_ALREADY_ACTIVE")
        if not start(handle, 0, None):
            raise ct.WinError(ct.get_last_error())
        _configuration(handle, name, image_sha256)
        require(_status(handle).state in (2,4), "ZTF_ISSUER_SCM_START_STATE")
        return True


def start_orientation_service(image_sha256):
    return _start_service_once(SERVICE, image_sha256)