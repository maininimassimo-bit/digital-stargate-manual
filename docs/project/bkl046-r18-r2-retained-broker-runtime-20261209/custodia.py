"""Hold a pinned Windows runtime tree under read-only file-handle custody."""
from contextlib import ExitStack, contextmanager
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path, PurePosixPath


MANIFEST = Path(r"O:\BKL046-R18-R2-Custodia-Runtime-Privato-20261209\runtime.json")
MANIFEST_SHA = "114e8aa99a0ff95c8ccfed28b86c21a71989b5ffc2041f640d84577c0c62de2f"
INSTALLED = Path(r"C:\Program Files\DSG-MARS-v12-Signer\python")
INVALID = c.c_void_p(-1).value


class AttrTag(c.Structure):
    _fields_ = [("attributes", w.DWORD), ("tag", w.DWORD)]


def bind(name, result, *args):
    method = getattr(KERNEL, name)
    method.restype = result
    method.argtypes = args
    return method


KERNEL = c.WinDLL("kernel32", use_last_error=True, winmode=0x800)
OPEN = bind("CreateFileW", w.HANDLE, w.LPCWSTR, w.DWORD, w.DWORD, c.c_void_p, w.DWORD, w.DWORD, w.HANDLE)
CLOSE = bind("CloseHandle", w.BOOL, w.HANDLE)
PATH = bind("GetFinalPathNameByHandleW", w.DWORD, w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD)
ATTR = bind("GetFileInformationByHandleEx", w.BOOL, w.HANDLE, c.c_int, c.c_void_p, w.DWORD)


def must(value):
    if not value:
        raise c.WinError(c.get_last_error())
    return value


def close(handle):
    must(CLOSE(handle))


def ordinary_relative(name):
    parts = name.split("/")
    return bool(name) and all(part not in ("", ".", "..") and not any(ch in part for ch in "\\:\0")
                              and not part.endswith((".", " ")) for part in parts)


def open_existing(path, access, shares, directory=False):
    flags = 0x00200000 | (0x02000000 if directory else 0)
    handle = OPEN(str(path), access, shares, None, 3, flags, None)
    if handle == INVALID:
        raise c.WinError(c.get_last_error())
    return handle


def retained(path, directory, shares=1):
    handle = open_existing(path, 0x81 if directory else 0x80000000, shares, directory)
    try:
        tag = AttrTag()
        must(ATTR(handle, 9, c.byref(tag), c.sizeof(tag)))
        if tag.attributes & 0x400 or bool(tag.attributes & 0x10) != directory:
            raise OSError("A runtime node is a reparse point or the wrong type")
        value = c.create_unicode_buffer(32768)
        size = PATH(handle, value, len(value), 0)
        if not 0 < size < len(value) or value.value.removeprefix("\\\\?\\").casefold() != str(path).casefold():
            raise OSError("A retained handle does not name its expected path")
        return handle
    except BaseException:
        close(handle)
        raise


def members(root):
    files, directories = set(), set()
    queue = [root]
    while queue:
        dir_path = queue.pop()
        with os.scandir(dir_path) as entries:
            for entry in entries:
                path = Path(entry.path)
                rel = path.relative_to(root).as_posix()
                flags = entry.stat(follow_symlinks=False).st_file_attributes
                if flags & 0x400:
                    raise OSError("A runtime entry is a reparse point")
                if flags & 0x10:
                    queue.append(path)
                    directories.add(rel)
                else:
                    files.add(rel)
    return files, directories


@contextmanager
def guard(root, manifest):
    expected_files = manifest["files"]
    expected_dirs = manifest["directories"]
    all_names = [*expected_files, *expected_dirs]
    if (not root.is_absolute() or len({name.casefold() for name in all_names}) != len(all_names)
            or not all(ordinary_relative(name) for name in all_names)):
        raise ValueError("Invalid runtime paths")
    if any(str(PurePosixPath(name).parent) not in {".", *expected_dirs} for name in all_names):
        raise ValueError("Inventory lists a node whose parent is not listed")
    with ExitStack() as stack:
        directories = [*reversed(root.parents[:-1]), root]
        directories.extend(root/name for name in sorted(expected_dirs, key=lambda x: (x.count("/"), x)))
        for path in directories:
            stack.callback(close, retained(path, True, 3 if path in root.parents else 1))
        streams = {}
        for name in expected_files:
            handle = retained(root/name, False)
            try:
                fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
            except BaseException:
                close(handle)
                raise
            stack.callback(os.close, fd)
            streams[name] = stack.enter_context(os.fdopen(fd, "rb", closefd=False))

        def verify():
            if members(root) != (set(expected_files), set(expected_dirs)):
                raise ValueError("Runtime inventory changed")
            for name, stream in streams.items():
                expected = expected_files[name]
                stream.seek(0)
                data = stream.read(expected["bytes"] + 1)
                if (len(data), sha256(data).hexdigest()) != (expected["bytes"], expected["sha256"]):
                    raise ValueError(f"Retained runtime content differs: {name}")

        verify()
        yield verify


def installed_manifest():
    raw = MANIFEST.read_bytes()
    if sha256(raw).hexdigest() != MANIFEST_SHA:
        raise ValueError("Frozen runtime inventory differs")
    plan = json.loads(raw)
    if len(plan["files"]) != 781 or len(plan["directories"]) != 55:
        raise ValueError("Unexpected frozen inventory")
    return plan
