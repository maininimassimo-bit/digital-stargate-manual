"""Stage exact FITS bytes and retain a Windows read handle excluding write and delete."""
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
import gzip
from hashlib import file_digest, sha256
import os
from pathlib import Path, PurePosixPath
import re
from uuid import uuid4

from fonte_r4 import identity, open_record, record_identity


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def path_below(root, relative):
    pieces = PurePosixPath(relative).parts
    require(bool(pieces) and all(re.fullmatch(r"[a-zA-Z0-9._-]+", part) and part not in (".","..")
                                 for part in pieces), "FITS_RELATIVE_PATH")
    parent = root
    directories = [(root,identity(root,directory=True))]
    for piece in pieces[:-1]:
        parent /= piece
        directories.append((parent,identity(parent,directory=True)))
    return parent / pieces[-1], directories


@dataclass(frozen=True)
class HeldFits:
    path: Path
    fitsSha256: str
    objectIdentity: tuple
    stream: object
    directoryIdentity: tuple

    def valid(self):
        require(not self.stream.closed, "FITS_HANDLE_CLOSED")
        require(identity(self.path.parent,directory=True) == self.directoryIdentity and
                identity(self.path) == self.objectIdentity ==
                record_identity(os.fstat(self.stream.fileno())), "FITS_HELD_OBJECT_CHANGED")
        return True


@contextmanager
def stage(root, scratch, descriptor):
    require(all(re.fullmatch(r"[a-f0-9]{64}",descriptor[k]) for k in ("archiveSha256","fitsSha256"))
            and type(descriptor["fitsBytes"]) is int and descriptor["fitsBytes"] > 0,
            "FITS_DESCRIPTOR")
    source, lineage = path_below(root, descriptor["relativePath"])
    scratch_id = identity(scratch,directory=True)
    require(source.suffix in (".fits",".gz"), "FITS_SUFFIX")
    output = scratch / ("held-"+uuid4().hex+".fits")
    created = False
    source_id = identity(source)
    written = 0
    digest = sha256()
    sealed = None
    try:
        with ExitStack() as stack:
            raw = stack.enter_context(open_record(source))
            require(record_identity(os.fstat(raw.fileno())) == source_id
                    and file_digest(raw,"sha256").hexdigest() == descriptor["archiveSha256"],
                    "FITS_ARCHIVE_READBACK")
            raw.seek(0)
            reader = stack.enter_context(gzip.GzipFile(fileobj=raw,mode="rb")) if source.suffix == ".gz" else raw
            with output.open("xb") as destination:
                created = True
                try:
                    for part in iter(lambda: reader.read(1 << 20),b""):
                        written += len(part)
                        require(written <= descriptor["fitsBytes"], "FITS_SIZE_EXCEEDED")
                        destination.write(part)
                        digest.update(part)
                    destination.flush()
                    os.fsync(destination.fileno())
                finally:
                    sealed = record_identity(os.fstat(destination.fileno()))
            require(written == descriptor["fitsBytes"] and digest.hexdigest() == descriptor["fitsSha256"],
                    "FITS_CONTENT_READBACK")
            retained = stack.enter_context(open_record(output))
            require(record_identity(os.fstat(retained.fileno())) == sealed and
                    file_digest(retained,"sha256").hexdigest() == descriptor["fitsSha256"],
                    "FITS_STAGE_READBACK")
            if not (all(identity(parent,directory=True) == parent_id for parent,parent_id in lineage)
                    and identity(source) == source_id):
                raise ValueError("FITS_SOURCE_LINEAGE_CHANGED")
            held = HeldFits(output,descriptor["fitsSha256"],sealed,retained,scratch_id)
            held.valid()
            yield held
            held.valid()
    finally:
        if created:
            require(identity(scratch,directory=True) == scratch_id and identity(output) == sealed,
                    "FITS_CLEANUP_IDENTITY")
            output.unlink()
