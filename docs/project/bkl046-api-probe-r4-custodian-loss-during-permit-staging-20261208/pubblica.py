"""Hold the permit stage exclusively and publish the same file by its original handle."""
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
from pathlib import Path
import secrets

ROOT = Path(__file__).resolve().parent
FINAL = "native-effects-permit.bin"
SOURCE_PIN = "4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd"

source = ROOT / "fonti" / "release_custody.py"
raw = source.read_bytes()
if sha256(raw).hexdigest() != SOURCE_PIN:
    raise ValueError("unverified NTFS adapter")
scope = {"__name__": "frozen_ntfs_adapter"}
exec(compile(raw, str(source), "exec"), scope)
WindowsFiles = scope["WindowsFiles"]
KERNEL = c.WinDLL("kernel32", use_last_error=True)


def api(name, restype, *args):
    function = getattr(KERNEL, name)
    function.argtypes, function.restype = args, restype
    return function


write_file = api("WriteFile", w.BOOL, w.HANDLE, w.LPCVOID, w.DWORD, c.POINTER(w.DWORD), w.LPVOID)
flush_file = api("FlushFileBuffers", w.BOOL, w.HANDLE)
invalid = c.c_void_p(-1).value


class RenameHeader(c.Structure):
    _fields_ = [("replace", w.DWORD), ("directory", w.HANDLE), ("byte_length", w.DWORD), ("filename", w.WCHAR)]


def rename_without_replace(files, file, target):
    encoded = str(target).encode("utf-16-le")
    offset = RenameHeader.filename.offset
    buffer = c.create_string_buffer(max(c.sizeof(RenameHeader), offset + len(encoded) + 2))
    header = RenameHeader.from_buffer(buffer)
    header.replace = 0
    header.directory = None
    header.byte_length = len(encoded)
    c.memmove(c.addressof(buffer)+offset, encoded, len(encoded))
    if not files.set_info(file, 3, buffer, len(buffer)):
        raise c.WinError(c.get_last_error())


def publish(operation, value, verify):
    operation = Path(operation)
    if not (operation.is_absolute() and operation.resolve(strict=True) == operation and
            operation.is_dir() and type(value) is bytes and len(value) == 32):
        raise ValueError("PERMIT_SCOPE")
    files = WindowsFiles()
    target = operation / FINAL
    with files.directory(operation.parent), files.directory(operation) as directory:
        identifier = files.identity(directory)
        if verify() is not True:
            raise ValueError("PERMIT_BEFORE_STAGE")
        stage = operation / (".effects-permit-" + secrets.token_hex(16) + ".pending")
        handle = files.open_file(str(stage), 0xC0010000, 0, None, 1, 0x00200080, None)
        if handle == invalid:
            raise c.WinError(c.get_last_error())
        renamed = False
        try:
            file_identity = files.identity(handle)
            actual = w.DWORD()
            payload = c.create_string_buffer(value)
            if not write_file(handle, payload, len(value), c.byref(actual), None):
                raise c.WinError(c.get_last_error())
            if actual.value != len(value):
                raise ValueError("PERMIT_SHORT_WRITE")
            if not flush_file(handle):
                raise c.WinError(c.get_last_error())
            if files.identity(directory) != identifier or verify() is not True:
                raise ValueError("PERMIT_BEFORE_RENAME")
            rename_without_replace(files, handle, target)
            renamed = True
            return file_identity
        finally:
            try:
                if not renamed:
                    remove = c.c_ubyte(1)
                    if not files.set_info(handle, 4, c.byref(remove), c.sizeof(remove)):
                        raise c.WinError(c.get_last_error())
            finally:
                if not files.close_handle(handle):
                    raise c.WinError(c.get_last_error())
