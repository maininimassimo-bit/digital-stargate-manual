"""Give the pinned peer query-and-wait access to a held process."""
from contextlib import contextmanager, ExitStack
import ctypes as ct
from ctypes import wintypes as w

from conferma import require
from sicurezza_canale_sonda import LOGON_SID, SERVICE_SID, advapi, free

SE_KERNEL_OBJECT=6
DACL_SECURITY_INFORMATION=4
OBSERVE=0x101000
pointer=ct.c_void_p
out_pointer=ct.POINTER(pointer)


class Trustee(ct.Structure):
    _fields_=[("multiple",pointer),("operation",w.LONG),("form",w.LONG),
              ("type",w.LONG),("name",pointer)]


class ExplicitAccess(ct.Structure):
    _fields_=[("mask",w.DWORD),("mode",w.LONG),("inherit",w.DWORD),("trustee",Trustee)]


class Acl(ct.Structure):
    _fields_=[("revision",w.BYTE),("reserved1",w.BYTE),("size",w.WORD),
              ("ace_count",w.WORD),("reserved2",w.WORD)]


def _api(name,args,result=w.DWORD):
    function=getattr(advapi,name)
    function.argtypes=args
    function.restype=result
    return function


_get=_api("GetSecurityInfo",(w.HANDLE,w.LONG,w.DWORD,out_pointer,out_pointer,out_pointer,out_pointer,out_pointer))
_set=_api("SetSecurityInfo",(w.HANDLE,w.LONG,w.DWORD,pointer,pointer,pointer,pointer))
_merge=_api("SetEntriesInAclW",(w.ULONG,ct.POINTER(ExplicitAccess),pointer,out_pointer))
_sid=_api("ConvertStringSidToSidW",(w.LPCWSTR,out_pointer),w.BOOL)


def _check(code):
    if code:
        raise ct.WinError(code)


@contextmanager
def _dacl(handle):
    value,descriptor=pointer(),pointer()
    _check(_get(handle,SE_KERNEL_OBJECT,DACL_SECURITY_INFORMATION,None,None,ct.byref(value),None,ct.byref(descriptor)))
    try:
        require(value.value is not None,"ZTF_PROCESS_ACL_NULL")
        yield value
    finally:
        free(descriptor)


def _bytes(acl):
    return ct.string_at(acl,ct.cast(acl,ct.POINTER(Acl)).contents.size)


@contextmanager
def permit_process_observation(handle,sid):
    """Preserve the original DACL and restore it after the peer connection."""
    require(isinstance(sid,str) and (SERVICE_SID.fullmatch(sid) or LOGON_SID.fullmatch(sid)),
            "ZTF_PROCESS_ACL_PRINCIPAL")
    peer=pointer()
    if not _sid(sid,ct.byref(peer)):
        raise ct.WinError(ct.get_last_error())
    with ExitStack() as stack:
        stack.callback(free,peer)
        original=stack.enter_context(_dacl(handle))
        original_bytes=_bytes(original)
        # GRANT_ACCESS. A SID trustee. No inheritance.
        entry=ExplicitAccess(OBSERVE,1,0,Trustee(None,0,0,0,peer))
        amended=pointer()
        _check(_merge(1,ct.byref(entry),original,ct.byref(amended)))
        stack.callback(free,amended)
        expected=_bytes(amended)
        _check(_set(handle,SE_KERNEL_OBJECT,DACL_SECURITY_INFORMATION,None,None,amended,None))
        try:
            with _dacl(handle) as observed:
                require(_bytes(observed)==expected,"ZTF_PROCESS_ACL_READBACK")
            yield
        finally:
            with _dacl(handle) as current:
                require(_bytes(current)==expected,"ZTF_PROCESS_ACL_DRIFT")
            _check(_set(handle,SE_KERNEL_OBJECT,DACL_SECURITY_INFORMATION,None,None,original,None))
            with _dacl(handle) as restored:
                require(_bytes(restored)==original_bytes,"ZTF_PROCESS_ACL_RESTORE")
