"""Atomically consume one enrollment nonce under the broker ledger directory."""
import ctypes as ct
from ctypes import wintypes as w
from pathlib import Path
import re
import stat

kernel=ct.WinDLL("kernel32",use_last_error=True)
create=kernel.CreateFileW
create.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,ct.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
create.restype=w.HANDLE
kernel.CloseHandle.argtypes=[w.HANDLE]
kernel.CloseHandle.restype=w.BOOL


def identity(path,*,is_dir):
    info=path.lstat()
    valid_type=stat.S_ISDIR(info.st_mode) if is_dir else stat.S_ISREG(info.st_mode)
    if not valid_type or info.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("PJSR_LEDGER_OBJECT_TYPE")
    return info.st_dev,info.st_ino,info.st_birthtime_ns


def bind_ledger(directory,expected_id):
    """The broker must establish and verify the directory ACL before binding."""
    root=Path(directory)
    if not root.is_absolute() or identity(root,is_dir=True)!=expected_id:
        raise ValueError("PJSR_LEDGER_DIRECTORY_PIN")

    def consume(session_nonce):
        if not isinstance(session_nonce,str) or not re.fullmatch("[a-f0-9]{32}",session_nonce):
            raise ValueError("PJSR_LEDGER_NONCE")
        if identity(root,is_dir=True)!=expected_id:
            raise ValueError("PJSR_LEDGER_DIRECTORY_DRIFT")
        file=root/(session_nonce+".claim")
        # No data access requested. Consuming the name is the only persistent operation.
        opened=create(str(file),0,0,None,1,0x80200000,None)
        if opened==ct.c_void_p(-1).value:
            code=ct.get_last_error()
            if code in {80,183}:
                raise ValueError("PJSR_LEDGER_ALREADY_CONSUMED")
            raise ct.WinError(code)
        if not kernel.CloseHandle(opened):
            raise ct.WinError(ct.get_last_error())
        if identity(root,is_dir=True)!=expected_id:
            raise ValueError("PJSR_LEDGER_DIRECTORY_DRIFT")
        marker=identity(file,is_dir=False)
        if file.stat().st_size!=0:
            raise ValueError("PJSR_LEDGER_MARKER_SIZE")
        return {"sessionNonce":session_nonce,"markerIdentity":":".join(map(str,marker))}

    return consume
