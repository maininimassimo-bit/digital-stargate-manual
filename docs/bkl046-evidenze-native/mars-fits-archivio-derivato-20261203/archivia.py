"""Offline candidate for publishing a held FITS evidence bundle on Windows."""
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
from zipfile import ZipFile, ZipInfo


def digest(raw):
    return sha256(raw).hexdigest()


def encode(row):
    return (json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def read_bound(path, limit, expected):
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if not 0 < len(raw) <= limit or digest(raw) != expected:
        raise ValueError(f"MARS_ARCHIVE_INPUT_PIN: {path.name}")
    return raw


def verify_zip(path, expected):
    with ZipFile(path) as archive:
        contents = archive.infolist()
        if [(x.filename, x.file_size) for x in contents] != [
            (leaf, len(raw)) for leaf, raw in expected.items()
        ]:
            raise ValueError("MARS_ARCHIVE_ZIP_MEMBERS")
        if any(archive.read(leaf) != raw for leaf, raw in expected.items()):
            raise ValueError("MARS_ARCHIVE_ZIP_READBACK")


def publish(folder, derived, destination, confirm):
    """Call within the custody context, while the three source handles remain held."""
    if os.name != "nt":
        raise RuntimeError("MARS_ARCHIVE_REQUIRES_WINDOWS_RENAME")
    proof = confirm()
    folder, derived, destination = map(Path, (folder, derived, destination))
    if destination.suffix != ".zip" or not destination.parent.is_dir():
        raise ValueError("MARS_ARCHIVE_DESTINATION")
    if os.path.lexists(destination):
        raise FileExistsError(destination)
    expected = {
        "native-receipt.json": read_bound(folder / "native-receipt.json", 8192, proof["receiptSha256"]),
        "native-output.fits": read_bound(folder / "native-output.fits", 32768, proof["productSha256"]),
        "derived.fits": read_bound(derived, 32768, proof["derivedSha256"]),
        "proof.json": encode(proof),
    }
    manifest = {
        "schema": "BKL046_MARS_DERIVED_FITS_ARCHIVE_V1",
        "reservation": proof["reservation"],
        "members": {leaf: digest(raw) for leaf, raw in expected.items()},
    }
    expected["manifest.json"] = encode(manifest)
    with tempfile.TemporaryDirectory(prefix=".mars-fits-stage-", dir=destination.parent) as scratch:
        temporary = Path(scratch) / "product.zip"
        with temporary.open("xb") as stream:
            with ZipFile(stream, "w") as archive:
                for leaf, raw in expected.items():
                    archive.writestr(ZipInfo(leaf), raw)
            stream.flush()
            os.fsync(stream.fileno())
        verify_zip(temporary, expected)
        if confirm() != proof:
            raise ValueError("MARS_ARCHIVE_CUSTODY_DRIFT")
        os.rename(temporary, destination)
        verify_zip(destination, expected)
    return dict(reservation=manifest["reservation"], archiveSha256=digest(destination.read_bytes()),
                manifestSha256=digest(expected["manifest.json"]))

