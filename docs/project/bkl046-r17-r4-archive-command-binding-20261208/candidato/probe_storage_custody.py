"""Read-only ordinary-directory and volume binding for a future R4 candidate."""

from dataclasses import dataclass
from pathlib import Path
import stat


PINNED = {
    Path('O:/'): (2927947086066889004, 1407374883553285, 1795451516735035400),
    Path('O:/dsg-shared-runtime-v3'): (2927947086066889004, 281474976710716, 1795451725387006200),
    Path('O:/dsg-shared-r4-permanent-v3'): (2927947086066889004, 281474976710718, 1795451725391212100),
}
WORK = Path('O:/dsg-shared-runtime-v3')
ARCHIVE = Path('O:/dsg-shared-r4-permanent-v3')
WORK_SHARE = Path('O:/')
DEVICE = 2927947086066889004
def directory_identity(path, expected_device):
    path = Path(path)
    if type(expected_device) is not int or expected_device != DEVICE or ".." in path.parts:
        raise ValueError("STORAGE_INVALID_ROUTE")
    if path.is_relative_to(WORK):
        root = WORK
        prefix = [WORK_SHARE, WORK]
    elif path.is_relative_to(ARCHIVE):
        root = ARCHIVE
        prefix = [WORK_SHARE, ARCHIVE]
    else:
        raise ValueError("STORAGE_UNKNOWN_ROOT")
    current = root
    for name in path.relative_to(root).parts:
        if ":" in name or name.endswith((" ", ".")) or current.joinpath(name).is_reserved():
            raise ValueError("STORAGE_INVALID_COMPONENT")
        current = current / name
        prefix.append(current)
    rows = []
    for item in prefix:
        info = item.lstat()
        row = info.st_dev, info.st_ino, info.st_birthtime_ns
        if (not stat.S_ISDIR(info.st_mode) or info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or row[0] != DEVICE or min(row) <= 0 or (item in PINNED and row != PINNED[item])):
            raise ValueError("STORAGE_PHYSICAL_IDENTITY_CHANGED")
        rows.append((item, row))
    return tuple(rows)


@dataclass(frozen=True)
class ArchiveDirectoryBinding:
    root: Path
    device: int
    ancestry: tuple

    @classmethod
    def capture(cls, root, expected_device):
        root = Path(root)
        return cls(root, expected_device, directory_identity(root, expected_device))

    def assert_current(self):
        if directory_identity(self.root, self.device) != self.ancestry:
            raise ValueError("ARCHIVE_ANCESTRY_IDENTITY_CHANGED")
        return True

    def verify_created_operation(self, operation_directory):
        operation_directory = Path(operation_directory)
        if operation_directory.parent != self.root:
            raise ValueError("ARCHIVE_OPERATION_WRONG_PARENT")
        observed = directory_identity(operation_directory, self.device)
        if observed[:-1] != self.ancestry:
            raise ValueError("ARCHIVE_ANCESTRY_IDENTITY_CHANGED")
        return observed[-1][1]


from contextlib import ExitStack, contextmanager
import ctypes
from ctypes import wintypes

BACKUP_SEMANTICS = 0x02000000

OPEN_REPARSE_POINT = 0x00200000

LIST_DIRECTORY_AND_READ_ATTRIBUTES = 0x81

SHARE_READ_WRITE = 3

OPEN_EXISTING = 3

ATTRIBUTE_TAG_INFO = 9

FILE_ID_INFO = 18

INVALID_HANDLE = ctypes.c_void_p(-1).value

class Attributes(ctypes.Structure):
    _fields_ = [("flags",wintypes.DWORD),("reparse_tag",wintypes.DWORD)]

class FileIdentity(ctypes.Structure):
    _fields_ = [("volume",ctypes.c_ulonglong),("identifier",ctypes.c_ubyte*16)]

class WinDirectories:
    def __init__(self):
        kernel = ctypes.WinDLL("kernel32",use_last_error=True)
        self.open = kernel.CreateFileW
        self.open.argtypes = [wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,
                              wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
        self.open.restype = wintypes.HANDLE
        self.info = kernel.GetFileInformationByHandleEx
        self.info.argtypes = [wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD]
        self.info.restype = wintypes.BOOL
        self.close = kernel.CloseHandle
        self.close.argtypes = [wintypes.HANDLE]
        self.close.restype = wintypes.BOOL

    @contextmanager
    def open_directory(self,path,access=LIST_DIRECTORY_AND_READ_ATTRIBUTES,share=SHARE_READ_WRITE):
        handle = self.open(str(path),access,share,None,OPEN_EXISTING,BACKUP_SEMANTICS|OPEN_REPARSE_POINT,None)
        if handle == INVALID_HANDLE:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            yield handle
        finally:
            if not self.close(handle):
                raise ctypes.WinError(ctypes.get_last_error())

    def identity(self, handle):
        attributes, identity = Attributes(),FileIdentity()
        for kind, data in ((ATTRIBUTE_TAG_INFO,attributes),(FILE_ID_INFO,identity)):
            if not self.info(handle,kind,ctypes.byref(data),ctypes.sizeof(data)):
                raise ctypes.WinError(ctypes.get_last_error())
        if not attributes.flags & stat.FILE_ATTRIBUTE_DIRECTORY or attributes.flags & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("ARCHIVE_HANDLE_NOT_ORDINARY_DIRECTORY")
        return identity.volume,int.from_bytes(bytes(identity.identifier),"little")

@contextmanager
def pin_directories(api,binding):
    with ExitStack() as holds:
        bound = []
        for directory,expected in binding.ancestry:
            handle = holds.enter_context(api.open_directory(directory))
            if api.identity(handle) != expected[:2]:
                raise ValueError('ARCHIVE_HELD_IDENTITY_MISMATCH')
            bound.append((handle,expected[:2]))
        binding.assert_current()
        yield bound
        if any(api.identity(handle) != expected for handle,expected in bound):
            raise ValueError('ARCHIVE_HELD_IDENTITY_CHANGED')
        binding.assert_current()

