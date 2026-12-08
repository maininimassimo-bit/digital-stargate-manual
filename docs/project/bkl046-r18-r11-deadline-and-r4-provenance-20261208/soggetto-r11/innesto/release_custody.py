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



# Publication through the original WindowsFiles handles.
from hashlib import sha256
import re

class RenameHeader(ctypes.Structure):
    _fields_ = [("replace", w.DWORD), ("directory", w.HANDLE),
                ("length", w.DWORD), ("filename", w.WCHAR)]


def need_archive(condition, reason):
    if not condition:
        raise ValueError("ARCHIVE_PUBLICATION_" + reason)


def rename_without_replace(files, handle, target):
    encoded = str(target).encode("utf-16-le")
    offset = RenameHeader.filename.offset
    buffer = ctypes.create_string_buffer(max(ctypes.sizeof(RenameHeader), offset + len(encoded) + 2))
    header = RenameHeader.from_buffer(buffer)
    header.length = len(encoded)
    ctypes.memmove(ctypes.addressof(buffer)+offset, encoded, len(encoded))
    if not files.set_info(handle, 3, buffer, len(buffer)):
        raise ctypes.WinError(ctypes.get_last_error())


@contextmanager
def directory_for_rename(files, path):
    handle = files.open(path, 0x10080, 3, 0x02000000)
    primary = None
    try:
        # FILE_ATTRIBUTE_TAG_INFO includes attributes and reparse tag.
        class Tag(ctypes.Structure):
            _fields_ = [("attributes", w.DWORD), ("tag", w.DWORD)]

        attributes = files.info(handle, 9, Tag).attributes
        need_archive(attributes & 0x10 and not attributes & 0x400, "STAGE_TYPE")
        yield handle
    except BaseException as error:
        primary = error
        raise
    finally:
        if not files.close_handle(handle):
            error = ctypes.WinError(ctypes.get_last_error())
            if primary is None:
                raise error
            primary.add_note(f"ARCHIVE_STAGE_CLOSE: {error!r}")


ARCHIVE_COMMIT = "archive-commit.json"
ARCHIVE_COMMIT_TEMP = ".archive-commit.pending"


def identity_record(identity):
    return [str(identity[0]), identity[1].hex()]


class ArchivePublication:
    """Bind the final directory to staging identity and consume the single attempt."""

    def __init__(self, *, files, root, root_identity, operation, reservation, guard):
        need_archive(re.fullmatch(r"[a-f0-9]{32}", operation) is not None, "OPERATION")
        need_archive(Path(root).is_absolute(), "ROOT")
        need_archive(re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", reservation) is not None, "RESERVATION")
        self.operation = operation
        self.reservation = reservation
        self.root = Path(root)
        self.stage = self.root / (".api-probe-" + operation + ".pending")
        self.target = self.root / ("api-probe-" + operation)
        self.root_identity = root_identity
        self.files = files
        self.guard = guard
        self.attempted = False
        self.published_identity = None
        self.published_members = None

    def publish(self, archive, accounting):
        need_archive(not self.attempted, "CONSUMED")
        self.attempted = True
        need_archive(type(archive) is bytes and 0 < len(archive) <= 268435456 and
             type(accounting) is bytes and 0 < len(accounting) <= 1048576, "BYTES")
        payloads = {"operation-prefinal.zip":archive, "postexit-accounting.json":accounting}
        with self.files.directory(self.root) as root_handle:
            need_archive(self.files.identity(root_handle) == self.root_identity, "ROOT_IDENTITY")
            self.guard("before-stage")
            self.stage.mkdir(exist_ok=False)
            with directory_for_rename(self.files, self.stage) as handle:
                original = self.files.identity(handle)
                identities = {}
                for leaf, data in payloads.items():
                    path = self.stage / leaf
                    identities[leaf] = self._write_new(path, data)
                    with self.files.reader(path) as (member, stream):
                        self._verify_member(member, stream, identities[leaf], data)
                    self.guard("verified-" + leaf)
                need_archive({p.name for p in self.stage.iterdir()} == set(payloads), "MEMBER_SET")
                self.guard("before-rename")
                need_archive(self.files.identity(root_handle) == self.root_identity and
                     self.files.identity(handle) == original, "RENAME_IDENTITY")
                rename_without_replace(self.files, handle, self.target)
            self.guard("after-rename")
            with self.files.directory(self.target) as published:
                need_archive(self.files.identity(published) == original, "PUBLISHED_IDENTITY")
                with ExitStack() as members:
                    records = {}
                    for leaf, data in payloads.items():
                        path = self.target / leaf
                        member, stream = members.enter_context(self.files.reader(path))
                        self._verify_member(member, stream, identities[leaf], data)
                        records[leaf] = {"path": path.as_posix(), "byteLength": len(data),
                                         "sha256": sha256(data).hexdigest()}
                    need_archive({p.name for p in self.target.iterdir()} == set(payloads), "MEMBER_SET")
                    commit = dict(protocol="DSG_CAL_API_ARCHIVE_COMMIT_V1", operation=self.operation,
                                  reservation=self.reservation, directory=identity_record(original),
                                  records={leaf: dict(identity=identity_record(identities[leaf]),
                                      byteLength=row["byteLength"], sha256=row["sha256"])
                                      for leaf, row in records.items()})
                    data = (json.dumps(commit, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")
                    staging_commit = self.target / ARCHIVE_COMMIT_TEMP
                    published_commit = self.target / ARCHIVE_COMMIT
                    identity = self._write_new(staging_commit, data)
                    marker, stream = members.enter_context(self.files.reader(staging_commit, delete=True))
                    self._verify_member(marker, stream, identity, data)
                    self.guard("before-commit")
                    need_archive({p.name for p in self.target.iterdir()} == set(payloads) | {ARCHIVE_COMMIT_TEMP},
                                 "COMMIT_MEMBER_SET")
                    rename_without_replace(self.files, marker, published_commit)
                    records[ARCHIVE_COMMIT] = {"path": published_commit.as_posix(), "byteLength": len(data),
                                               "sha256": sha256(data).hexdigest()}
                    identities[ARCHIVE_COMMIT] = identity
                    need_archive({p.name for p in self.target.iterdir()} == set(records), "COMMITTED_MEMBER_SET")
                    self.guard("after-commit")
                    self.published_identity = original
                    self.published_members = identities
                    return records

    def _write_new(self, path, data):
        with path.open("xb") as stream:
            identity = self.files.identity(msvcrt.get_osfhandle(stream.fileno()))
            need_archive(stream.write(data) == len(data), "STAGE_SHORT_WRITE")
            stream.flush()
            os.fsync(stream.fileno())
            return identity

    def _verify_member(self, handle, stream, identity, data):
        need_archive(self.files.identity(handle) == identity, "MEMBER_IDENTITY")
        basic = self.files.info(handle, 0, BasicInfo)
        standard = self.files.info(handle, 1, StandardInfo)
        need_archive(not basic.attributes & (_DIRECTORY | _REPARSE_POINT) and
                     not standard.directory and not standard.delete_pending and
                     standard.links == 1 and standard.size == len(data), "MEMBER_METADATA")
        view = memoryview(data)
        for offset in range(0, len(view), 1048576):
            expected = view[offset:offset + 1048576]
            need_archive(stream.read(len(expected)) == expected, "MEMBER_READBACK")
        need_archive(not stream.read(1), "MEMBER_READBACK")
