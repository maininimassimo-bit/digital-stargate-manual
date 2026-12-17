"""Restrict a local orientation pipe to the expected Windows principals."""
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
import re

from conferma import require
from fonte_r4 import kernel

LOGON_SID = re.compile(r"S-1-5-5-[0-9]+-[0-9]+")
SERVICE_SID = re.compile(r"S-1-5-80-(?:[0-9]+-){4}[0-9]+")
CLIENT_MASK = 0x12018B
SERVER_MASK = CLIENT_MASK | 0x4
advapi = ct.WinDLL("advapi32", use_last_error=True)
convert = advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW
convert.argtypes = (w.LPCWSTR, w.DWORD, ct.POINTER(ct.c_void_p), ct.POINTER(w.ULONG))
convert.restype = w.BOOL
free = kernel.LocalFree
free.argtypes = (w.HLOCAL,)
free.restype = w.HLOCAL


class SecurityAttributes(ct.Structure):
    _fields_ = [("length", w.DWORD), ("descriptor", ct.c_void_p), ("inherit", w.BOOL)]


@contextmanager
def endpoint_attributes(*, logon_sid, service_sid, service_is_server):
    """The client gets individual rights with no right to create a pipe instance."""
    require(bool(LOGON_SID.fullmatch(logon_sid) and SERVICE_SID.fullmatch(service_sid))
            and type(service_is_server) is bool, "ZTF_PROBE_PIPE_SECURITY_PRINCIPAL")
    server, client = (service_sid, logon_sid) if service_is_server else (logon_sid, service_sid)
    sddl = f"D:P(A;;{SERVER_MASK:#x};;;{server})(A;;{CLIENT_MASK:#x};;;{client})"
    descriptor = ct.c_void_p()
    if not convert(sddl, 1, ct.byref(descriptor), None):
        raise ct.WinError(ct.get_last_error())
    attrs = SecurityAttributes(ct.sizeof(SecurityAttributes), descriptor, False)
    try:
        yield ct.addressof(attrs)
    finally:
        free(descriptor)
