"""One-shot publication of the two immutable API probe archive files."""
from contextlib import contextmanager
from hashlib import sha256
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import re


class RenameHeader(c.Structure):
    _fields_ = [("replace", w.DWORD), ("directory", w.HANDLE),
                ("length", w.DWORD), ("filename", w.WCHAR)]


def need(condition, reason):
    if not condition:
        raise ValueError("ARCHIVE_PUBLICATION_" + reason)


def rename_without_replace(files, handle, target):
    encoded = str(target).encode("utf-16-le")
    offset = RenameHeader.filename.offset
    buffer = c.create_string_buffer(max(c.sizeof(RenameHeader), offset + len(encoded) + 2))
    header = RenameHeader.from_buffer(buffer)
    header.length = len(encoded)
    c.memmove(c.addressof(buffer)+offset, encoded, len(encoded))
    if not files.set_info(handle, 3, buffer, len(buffer)):
        raise c.WinError(c.get_last_error())


@contextmanager
def directory_for_rename(files, path):
    handle = files.open(path, 0x10080, 3, 0x02000000)
    primary = None
    try:
        # FILE_ATTRIBUTE_TAG_INFO includes attributes and reparse tag.
        class Tag(c.Structure):
            _fields_ = [("attributes", w.DWORD), ("tag", w.DWORD)]

        attributes = files.info(handle, 9, Tag).attributes
        need(attributes & 0x10 and not attributes & 0x400, "STAGE_TYPE")
        yield handle
    except BaseException as error:
        primary = error
        raise
    finally:
        if not files.close_handle(handle):
            error = c.WinError(c.get_last_error())
            if primary is None:
                raise error
            primary.add_note(f"ARCHIVE_STAGE_CLOSE: {error!r}")


class ArchivePublication:
    """Bind the final directory to staging identity and consume the single attempt."""

    def __init__(self, *, files, root, root_identity, operation, write_exclusive, read_regular, guard):
        need(re.fullmatch(r"[a-f0-9]{32}", operation) is not None, "OPERATION")
        need(Path(root).is_absolute(), "ROOT")
        self.root = Path(root)
        self.stage = self.root / (".api-probe-" + operation + ".pending")
        self.target = self.root / ("api-probe-" + operation)
        self.root_identity = root_identity
        self.files = files
        self.write_exclusive = write_exclusive
        self.read_regular = read_regular
        self.guard = guard
        self.attempted = False
        self.published_identity = None

    def publish(self, archive, accounting):
        need(not self.attempted, "CONSUMED")
        self.attempted = True
        need(type(archive) is bytes and 0 < len(archive) <= 268435456 and
             type(accounting) is bytes and 0 < len(accounting) <= 1048576, "BYTES")
        payloads = {"operation-prefinal.zip":archive, "postexit-accounting.json":accounting}
        with self.files.directory(self.root) as root_handle:
            need(self.files.identity(root_handle) == self.root_identity, "ROOT_IDENTITY")
            self.guard("before-stage")
            self.stage.mkdir(exist_ok=False)
            with directory_for_rename(self.files, self.stage) as handle:
                original = self.files.identity(handle)
                for leaf, data in payloads.items():
                    path = self.stage / leaf
                    self.write_exclusive(path, data)
                    need(self.read_regular(path, self.stage, limit=len(data)) == data, "STAGE_READBACK")
                    self.guard("verified-" + leaf)
                need({p.name for p in self.stage.iterdir()} == set(payloads), "MEMBER_SET")
                self.guard("before-rename")
                need(self.files.identity(root_handle) == self.root_identity and
                     self.files.identity(handle) == original, "RENAME_IDENTITY")
                rename_without_replace(self.files, handle, self.target)
            self.guard("after-rename")
            with self.files.directory(self.target) as published:
                need(self.files.identity(published) == original, "PUBLISHED_IDENTITY")
                records = {leaf: self._verify_final(leaf, data) for leaf, data in payloads.items()}
                self.published_identity = original
                return records

    def _verify_final(self, leaf, data):
        path = self.target / leaf
        need(self.read_regular(path, self.target, limit=len(data)) == data, "PUBLISHED_READBACK")
        return {"path":path.as_posix(), "byteLength":len(data), "sha256":sha256(data).hexdigest()}
