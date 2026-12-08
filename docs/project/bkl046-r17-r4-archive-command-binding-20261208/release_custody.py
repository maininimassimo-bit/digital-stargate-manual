"""Handle-based release for the identity-v2 coordinator candidate."""
from contextlib import ExitStack, contextmanager
import ctypes
from ctypes import wintypes as w
import json
import msvcrt
import os
from pathlib import Path

_READ = 0x80000000
_DELETE = 0x00010000
_READ_ATTRIBUTES = 0x80
_SHARE_READ = 1
_SHARE_WRITE = 2
_OPEN_EXISTING = 3
_OPEN_REPARSE_POINT = 0x00200000
_BACKUP_SEMANTICS = 0x02000000
_DIRECTORY = 0x10
_REPARSE_POINT = 0x400
_FILE_DISPOSITION_INFO = 4
_INVALID_HANDLE = ctypes.c_void_p(-1).value


class FileId(ctypes.Structure):
    _fields_ = [('volume', ctypes.c_ulonglong), ('identifier', ctypes.c_ubyte * 16)]


class BasicInfo(ctypes.Structure):
    _fields_ = [('creation', ctypes.c_longlong), ('access', ctypes.c_longlong),
                ('write', ctypes.c_longlong), ('change', ctypes.c_longlong),
                ('attributes', w.DWORD)]


class StandardInfo(ctypes.Structure):
    _fields_ = [('allocated', ctypes.c_longlong), ('size', ctypes.c_longlong),
                ('links', w.DWORD), ('delete_pending', ctypes.c_ubyte),
                ('directory', ctypes.c_ubyte)]


class DispositionInfo(ctypes.Structure):
    _fields_ = [('delete_file', w.BOOL)]


def need(condition, reason):
    if not condition:
        raise RuntimeError('R4_RELEASE_' + reason)


class WindowsFiles:
    def __init__(self):
        dll = ctypes.WinDLL('kernel32', use_last_error=True)
        self.open_file = dll.CreateFileW
        self.open_file.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
        self.open_file.restype = w.HANDLE
        self.close_handle = dll.CloseHandle
        self.close_handle.argtypes = [w.HANDLE]
        self.close_handle.restype = w.BOOL
        self.get_info = dll.GetFileInformationByHandleEx
        self.get_info.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
        self.get_info.restype = w.BOOL
        self.set_info = dll.SetFileInformationByHandle
        self.set_info.argtypes = self.get_info.argtypes
        self.set_info.restype = w.BOOL

    def open(self, path, access, sharing, flags):
        handle = self.open_file(str(path), access, sharing, None, _OPEN_EXISTING,
                                flags | _OPEN_REPARSE_POINT, None)
        if handle == _INVALID_HANDLE:
            raise ctypes.WinError(ctypes.get_last_error())
        return handle

    def info(self, handle, label, structure):
        data = structure()
        if not self.get_info(handle, label, ctypes.byref(data), ctypes.sizeof(data)):
            raise ctypes.WinError(ctypes.get_last_error())
        return data

    def identity(self, handle):
        info = self.info(handle, 18, FileId)
        result = info.volume, bytes(info.identifier)
        need(result[0] != 0 and any(result[1]), 'FILE_ID')
        return result

    @contextmanager
    def directory(self, path):
        handle = self.open(path, _READ_ATTRIBUTES, _SHARE_READ | _SHARE_WRITE, _BACKUP_SEMANTICS)
        try:
            attributes = self.info(handle, 0, BasicInfo).attributes
            need(attributes & _DIRECTORY and not attributes & _REPARSE_POINT, 'DIRECTORY_ALIAS')
            yield handle
        finally:
            if not self.close_handle(handle):
                raise ctypes.WinError(ctypes.get_last_error())

    @contextmanager
    def reader(self, path, *, delete=False):
        access = _READ | _DELETE if delete else _READ
        handle = self.open(path, access, _SHARE_READ, 0)
        try:
            fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            self.close_handle(handle)
            raise
        with os.fdopen(fd, 'rb') as stream:
            yield handle, stream

    def snapshot(self, handle, stream):
        def metadata():
            basic = self.info(handle, 0, BasicInfo)
            standard = self.info(handle, 1, StandardInfo)
            need(not basic.attributes & (_DIRECTORY | _REPARSE_POINT) and not standard.directory and
                 not standard.delete_pending and standard.links == 1 and 0 < standard.size <= 4096,
                 'RECORD_TYPE_OR_SIZE')
            return (self.identity(handle), basic.creation, basic.write, basic.change,
                    basic.attributes, standard.size)
        before = metadata()
        stream.seek(0)
        raw = stream.read(before[-1] + 1)
        need(len(raw) == before[-1] and metadata() == before, 'RECORD_MUTATED_DURING_READ')
        return before, raw

    def delete_on_close(self, handle):
        disposition = DispositionInfo(True)
        if not self.set_info(handle, _FILE_DISPOSITION_INFO, ctypes.byref(disposition), ctypes.sizeof(disposition)):
            raise ctypes.WinError(ctypes.get_last_error())


class ReleaseRecords:
    """Track only newly written records and retain their identity through checked release."""

    def __init__(self, state, reservation):
        self.state = Path(state)
        self.names = ('active.json', reservation + '-acquired.json', reservation + '-original.json')
        self.receipt = self.state / (reservation + '-released.json')
        self.api = WindowsFiles()
        self.chain = (*reversed(self.state.parents), self.state)
        self.witness = None
        self.records = {}
        self.attempted = False

    @contextmanager
    def directories(self):
        with ExitStack() as stack:
            handles = [stack.enter_context(self.api.directory(path)) for path in self.chain]
            witness = tuple(self.api.identity(handle) for handle in handles)
            if self.witness is None:
                self.witness = witness
            else:
                need(witness == self.witness, 'STATE_DIRECTORY_CHANGED')
            yield witness[-1][0]

    def write(self, name, value):
        need(name in self.names and name not in self.records and not self.attempted, 'WRITE_SLOT')
        path = self.state / name
        raw = json.dumps(value, ensure_ascii=False, indent=2).replace('\n', '\r\n').encode('utf-8')
        with self.directories() as volume:
            with path.open('xb') as written:
                created_id = self.api.identity(msvcrt.get_osfhandle(written.fileno()))
                written.write(raw)
                written.flush()
                os.fsync(written.fileno())
            with self.api.reader(path) as (handle, stream):
                meta, readback = self.api.snapshot(handle, stream)
                need(meta[0] == created_id and created_id[0] == volume and readback == raw, 'WRITE_READBACK')
                self.records[name] = meta, readback

    def release(self, receipt_value, write_receipt):
        need(not self.attempted, 'ALREADY_ATTEMPTED')
        self.attempted = True
        need(set(self.records) == set(self.names), 'INCOMPLETE_BINDING')
        with self.directories(), ExitStack() as records:
            for name in self.names[1:]:
                handle, stream = records.enter_context(self.api.reader(self.state / name))
                need(self.api.snapshot(handle, stream) == self.records[name], 'RECORD_CHANGED:' + name)
            active = self.state / self.names[0]
            with self.api.reader(active, delete=True) as (handle, stream):
                need(self.api.snapshot(handle, stream) == self.records[self.names[0]],
                     'RECORD_CHANGED:active.json')
                # Keep the original receipt-before-delete order. An interrupted or
                # failed delete leaves active.json in place and the gate occupied.
                write_receipt(self.receipt, receipt_value)
                self.api.delete_on_close(handle)
            try:
                active.lstat()
            except FileNotFoundError:
                return
            raise RuntimeError('R4_RELEASE_ACTIVE_STILL_PRESENT')

