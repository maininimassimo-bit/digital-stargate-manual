"""Publish one catalogued file through its live NTFS staging handle."""

from contextlib import ExitStack
import ctypes
from ctypes import wintypes
from hashlib import sha256
import msvcrt
import os
from pathlib import PurePosixPath
import re
import uuid


class FileRenameInfo(ctypes.Structure):
    _fields_ = [('replace', wintypes.DWORD), ('directory', wintypes.HANDLE),
                ('name_length', wintypes.DWORD), ('name', wintypes.WCHAR * 1)]


def rename(api, handle, target, replace):
    name = str(target).encode('utf-16-le')
    size = max(ctypes.sizeof(FileRenameInfo), FileRenameInfo.name.offset + len(name) + 2)
    raw = ctypes.create_string_buffer(size)
    info = FileRenameInfo.from_buffer(raw)
    info.replace = int(replace)
    info.directory = None
    info.name_length = len(name)
    ctypes.memmove(ctypes.addressof(raw) + FileRenameInfo.name.offset, name, len(name))
    if not api.set_info(handle, 3, raw, size):
        raise ctypes.WinError(ctypes.get_last_error())


def publish_one(*, api, types, hold_directories, observe_artifact, root, root_identity, step, raw, authorize):
    leaf = step['id']
    relative = PurePosixPath(leaf)
    if not re.fullmatch(r'(?:[a-zA-Z0-9][a-zA-Z0-9_.-]*/)?[a-zA-Z0-9][a-zA-Z0-9_.-]*', leaf):
        raise ValueError('R4_NATIVE_PUBLICATION_LEAF')
    if relative.as_posix() != leaf or relative.parts[0].lower() == 'state':
        raise ValueError('R4_NATIVE_PUBLICATION_LEAF')
    if not 0 < len(raw) <= 1048576 or sha256(raw).hexdigest() != step['after']:
        raise ValueError('R4_NATIVE_PUBLICATION_BYTES')
    target = root.joinpath(*relative.parts)
    volume = root_identity[0]
    with ExitStack() as held:
        parents = hold_directories(api, types, held, target.parent)
        identities = tuple(map(api.identity, parents))
        if identities[len(root.parents)] != root_identity or identities[-1][0] != volume:
            raise ValueError('R4_NATIVE_PUBLICATION_PARENT_IDENTITY')

        def verify_before():
            if authorize(step) is not True:
                raise ValueError('R4_NATIVE_PUBLICATION_AUTHORITY')
            if observe_artifact(api, types, root, leaf, volume) != step['before']:
                raise ValueError('R4_NATIVE_PUBLICATION_PREDECESSOR')

        verify_before()
        pending = target.parent / f'.r4-pending-{uuid.uuid4().hex}'
        # GENERIC_READ, GENERIC_WRITE, DELETE with share mode zero and CREATE_NEW.
        handle = api.open_file(str(pending), 0xC0010000, 0, None, 1, 0x00200000, None)
        if handle == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            fd = msvcrt.open_osfhandle(handle, os.O_RDWR | os.O_BINARY)
        except BaseException:
            api.close_handle(handle)
            raise

        with os.fdopen(fd, 'w+b') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            stream.seek(0)
            if sha256(stream.read(len(raw) + 1)).hexdigest() != step['after']:
                raise ValueError('R4_NATIVE_PUBLICATION_STAGE_HASH')
            staged_identity = api.identity(handle)
            if staged_identity[0] != volume or api.info(handle, 1, types['StandardInfo']).links != 1:
                raise ValueError('R4_NATIVE_PUBLICATION_STAGE_IDENTITY')
            verify_before()
            rename(api, handle, target, replace=step['before'] is not None)
            if api.identity(handle) != staged_identity:
                raise ValueError('R4_NATIVE_PUBLICATION_RENAMED_IDENTITY')

        if observe_artifact(api, types, root, leaf, volume) != step['after']:
            raise ValueError('R4_NATIVE_PUBLICATION_READBACK')
        return staged_identity
