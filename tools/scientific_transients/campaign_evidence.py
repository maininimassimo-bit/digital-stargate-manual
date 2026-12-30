"""Isolated Windows release evidence holder. No authority or R4 commands."""
import ctypes as c, os, hashlib, re
from ctypes import wintypes as w
from pathlib import Path
from contextlib import contextmanager, ExitStack
k = c.WinDLL('kernel32', use_last_error=True) if os.name == 'nt' else None
# Hold ancestors against deletion. Evidence handles also deny writing.
OPEN_REPARSE_BACKUP = 0x02200000
GENERIC_READ = 0x80000000
ATTRIBUTES = 0x80
SHARE_RW, SHARE_READ = 3, 1
D, H, P = (w.DWORD, w.HANDLE, c.c_void_p)

def api(n, r, *a):
    if k is None:
        return None
    f = getattr(k, n)
    f.restype = r
    f.argtypes = a
    return f
op = api('CreateFileW', H, w.LPCWSTR, D, D, P, D, D, H)
close = api('CloseHandle', w.BOOL, H)
read = api('ReadFile', w.BOOL, H, P, D, c.POINTER(D), P)
seek = api('SetFilePointerEx', w.BOOL, H, c.c_longlong, P, D)

class Info(c.Structure):
    _fields_ = [('attrs', D), ('times', D * 6), ('volume', D), ('high', D), ('low', D), ('links', D), ('index', D * 2)]
info = api('GetFileInformationByHandle', w.BOOL, H, c.POINTER(Info))

def need(ok):
    if not ok:
        raise ValueError('EVIDENCE_UNCONFIRMED')

def check(ok):
    if not ok:
        raise c.WinError(c.get_last_error())

@contextmanager
def hold(path, folder):
    h = op(str(path), ATTRIBUTES if folder else GENERIC_READ, SHARE_RW if folder else SHARE_READ, None, 3, OPEN_REPARSE_BACKUP, None)
    check(h != P(-1).value)
    try:
        i = Info()
        check(info(h, c.byref(i)))
        need(not i.attrs & 1024 and bool(i.attrs & 16) == folder)
        if not folder:
            need(i.links == 1 and i.high == 0 and (0 < i.low <= 1048576))
        yield (h, (i.volume, *i.index), i.low)
    finally:
        check(close(h))

def digest(h, size):
    check(seek(h, 0, None, 0))
    buf = c.create_string_buffer(size + 1)
    got = D()
    check(read(h, buf, len(buf), c.byref(got), None))
    need(got.value == size)
    return hashlib.sha256(buf.raw[:size]).hexdigest()
drive_type = api('GetDriveTypeW', w.UINT, w.LPCWSTR)

@contextmanager
def release_guard(directory, pins):
    # Offline protocol tests retain the caller's byte checks elsewhere.
    if os.name != 'nt':
        yield (lambda: None)
        return
    need(directory.is_absolute() and drive_type(directory.anchor) == 3)
    need(len(directory.drive) == 2 and '..' not in directory.parts)
    need(bool(pins))
    with ExitStack() as stack:
        folders = set()
        entries = {}
        identities = set()
        for path, pin in sorted(pins.items()):
            need(path.is_relative_to(directory) and re.fullmatch('[a-f0-9]{64}', pin))
            need(all((re.fullmatch('[a-zA-Z0-9_ .~-]+', s) and (not s.endswith(('.', ' '))) for s in path.parts[1:])))
            for parent in reversed(path.parents):
                if parent not in folders:
                    stack.enter_context(hold(parent, True))
                    folders.add(parent)
            h, i, n = stack.enter_context(hold(path, False))
            need(i not in identities)
            identities.add(i)
            entries[path] = (h, i, n, pin)

        def verify():
            for path, (h, i, n, pin) in entries.items():
                with hold(path, False) as (h2, i2, n2):
                    need((i, n) == (i2, n2) and digest(h, n) == digest(h2, n2) == pin)
        verify()
        yield verify
        verify()
