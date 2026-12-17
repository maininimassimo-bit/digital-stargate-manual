"""Freeze pinned aperture records and verify the snapshot using the independent oracle."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from oracle_compare import BINDING, verify
from terminal_contract import SEAL_LIMIT, SEAL_NAME, require, unique_fields, verify_seal

ARCHIVE_LIMIT = 4 * 1024 * 1024
BINDING_NAME = "binding.json"
BASE = {SEAL_NAME, BINDING_NAME}
RESULT_LIMIT = 2048


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, limit):
    require(path.resolve(strict=True) == path, "IGAPS_APPOST_PATH")
    initial = path.lstat()
    keys = ("st_dev", "st_ino", "st_size", "st_mtime_ns",
            "st_birthtime_ns", "st_nlink")

    def same(info):
        return all(getattr(info, key) == getattr(initial, key) for key in keys)

    require(stat.S_ISREG(initial.st_mode) and not initial.st_file_attributes & 0x400
            and initial.st_nlink == 1 and 0 < initial.st_size <= limit, "IGAPS_APPOST_FILE")
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        require(same(opened), "IGAPS_APPOST_FILE_MOVED")
        raw = stream.read(limit + 1)
        final = os.fstat(stream.fileno())
        require(len(raw) == initial.st_size and same(final) and opened.st_ctime_ns == final.st_ctime_ns,
                "IGAPS_APPOST_FILE_CHANGED")
    latest = path.lstat()
    require(same(latest) and initial.st_ctime_ns == latest.st_ctime_ns, "IGAPS_APPOST_FILE_CHANGED")
    return raw


def directory(path):
    require(path.is_absolute() and path.resolve(strict=True) == path, "IGAPS_APPOST_DIRECTORY_PATH")
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and not info.st_file_attributes & 0x400,
            "IGAPS_APPOST_DIRECTORY_TYPE")
    return (info.st_dev, info.st_ino, info.st_birthtime_ns)


def checked_metadata(load, context, names):
    seal = load(SEAL_NAME, SEAL_LIMIT)
    index = verify_seal(seal, context)
    expected = {key: index[key] for key in BINDING}
    expected["pid"] = context["originalParent"]["pid"]
    expected["creationFiletime"] = context["originalParent"]["creationFiletime"]
    bound = load(BINDING_NAME, 8192)
    binding = json.loads(bound, object_pairs_hook=unique_fields)
    require(type(binding) is dict and type(binding.get("pid")) is int and binding == expected,
            "IGAPS_APPOST_BINDING")
    rows = {case["id"] + ".json": case["sha256"] for case in index["cases"]}
    require(not BASE.intersection(rows) and names == BASE | rows.keys(), "IGAPS_APPOST_SET")
    return {BINDING_NAME: bound, SEAL_NAME: seal}, rows


def checked_rows(load, rows):
    for name, pin in rows.items():
        raw = load(name, RESULT_LIMIT)
        require(digest(raw) == pin, "IGAPS_APPOST_CASE_PIN")
        yield name, raw


def snapshot(source, target, context):
    source_id, destination_id = directory(source), directory(target.parent)
    require(source.name == context["requestId"] and target.name == "aperture-results.zip"
            and not target.parent.is_relative_to(source), "IGAPS_APPOST_SCOPE")
    names = {path.name for path in source.iterdir()}

    def load(name, limit):
        return read(source / name, limit)

    metadata, rows = checked_metadata(load, context, names)
    files = {**metadata, **dict(checked_rows(load, rows))}
    require(directory(source) == source_id and directory(target.parent) == destination_id
            and {path.name for path in source.iterdir()} == names
            and all(load(name, len(raw)) == raw for name, raw in metadata.items()),
            "IGAPS_APPOST_SOURCE_CHANGED")
    with target.open("xb") as stream, ZipFile(stream, "w", ZIP_STORED) as archive:
        for name, raw in sorted(files.items()):
            archive.writestr(ZipInfo(name, (1980, 1, 1, 0, 0, 0)), raw)
    require(directory(target.parent) == destination_id, "IGAPS_APPOST_TARGET_CHANGED")
    result = read(target, ARCHIVE_LIMIT)
    with ZipFile(BytesIO(result)) as archive:
        require(archive.namelist() == sorted(files) and
                all(archive.read(name) == value for name, value in files.items()),
                "IGAPS_APPOST_READBACK")
    return digest(result)


def replay(content, archive_pin, context, oracle, manifest):
    require(type(content) is bytes and 0 < len(content) <= ARCHIVE_LIMIT
            and digest(content) == archive_pin, "IGAPS_APPOST_ARCHIVE_PIN")
    with ZipFile(BytesIO(content)) as archive:
        names = archive.namelist()
        require(len(names) == 564 and len(set(names)) == len(names), "IGAPS_APPOST_ARCHIVE_SET")

        def load(name, limit):
            entry = archive.getinfo(name)
            require(0 < entry.file_size <= limit and entry.compress_type == ZIP_STORED
                    and entry.compress_size == entry.file_size and not entry.flag_bits & 1,
                    "IGAPS_APPOST_ARCHIVE_MEMBER")
            raw = archive.read(entry)
            require(len(raw) == entry.file_size, "IGAPS_APPOST_ARCHIVE_SIZE")
            return raw

        metadata, rows = checked_metadata(load, context, set(names))
        with TemporaryDirectory(prefix="igaps-aperture-replay-") as temporary:
            isolated = Path(temporary).resolve(strict=True) / context["requestId"]
            isolated.mkdir()
            for name, raw in (*metadata.items(), *checked_rows(load, rows)):
                with (isolated / name).open("xb") as stream:
                    stream.write(raw)
            report = verify(isolated, oracle, manifest, context["sealSha256"])
    return dict(report, schema="BKL046_IGAPS_APERTURE_ARCHIVE_REPLAY_V1",
                requestId=context["requestId"], reservation=context["reservation"],
                archiveSha256=archive_pin)
