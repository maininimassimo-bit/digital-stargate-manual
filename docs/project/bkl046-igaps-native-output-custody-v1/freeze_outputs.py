"""Freeze and validate a single IGAPS output directory without modifying it."""
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import sys
from zipfile import ZipFile, ZipInfo, ZIP_STORED

HEX = re.compile(r"[a-f0-9]{64}")
NAME = re.compile(r"[a-zA-Z0-9-]+[.]f32")
SCOPE = ("requestId", "reservation", "subjectSha256", "admissionBindingSha256",
         "inputManifestSha256", "pid", "creationFiletime")


def require(value, code):
    if not value:
        raise ValueError(code)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, limit):
    initial = path.lstat()
    keys = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_birthtime_ns", "st_nlink")

    def same(info):
        return all(getattr(info, key) == getattr(initial, key) for key in keys)

    require(stat.S_ISREG(initial.st_mode) and not initial.st_file_attributes & 0x400
            and initial.st_nlink == 1 and 0 < initial.st_size <= limit, "IGAPS_FREEZE_FILE")
    from os import fstat
    with path.open("rb") as stream:
        require(same(fstat(stream.fileno())), "IGAPS_FREEZE_MOVED")
        raw = stream.read(limit + 1)
        require(len(raw) == initial.st_size and same(fstat(stream.fileno())), "IGAPS_FREEZE_CHANGED")
    require(same(path.lstat()), "IGAPS_FREEZE_CHANGED")
    return raw, initial.st_mtime_ns


def directory(path):
    require(path.is_absolute() and path.resolve(strict=True) == path, "IGAPS_FREEZE_PATH")
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and not info.st_file_attributes & 0x400,
            "IGAPS_FREEZE_DIRECTORY")
    return (info.st_dev, info.st_ino, info.st_birthtime_ns)


def unique(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "IGAPS_FREEZE_DUPLICATE_JSON_FIELD")
        value[key] = item
    return value


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique)


def freeze(source, output, expected):
    num = source / "numerical"
    root_identity, numerical_identity = directory(source), directory(num)
    require(set(expected) == set(SCOPE), "IGAPS_FREEZE_EXPECTED_FIELDS")
    require(output.name == "numerical.zip" and output.parent != source
            and not output.parent.is_relative_to(source), "IGAPS_FREEZE_ARCHIVE_PATH")
    destination_identity = directory(output.parent)
    top_names = {"binding.json", "numerical-seal.json", "numerical"}
    require({item.name for item in source.iterdir()} == top_names, "IGAPS_FREEZE_ROOT_CONTENTS")
    bound = read(source / "binding.json", 4096)[0]
    seal, stamp = read(source / "numerical-seal.json", 4096)
    inventory = read(num / "uscite.json", 1048576)[0]
    require(decode(bound) == expected, "IGAPS_FREEZE_BINDING")
    require(decode(seal) == dict(schema="BKL046_IGAPS_NUMERICAL_SEAL_V1",
                                bindingSha256=digest(bound), manifestSha256=digest(inventory),
                                images=2660), "IGAPS_FREEZE_SEAL")
    rows = decode(inventory)["images"]
    require(len(rows) == 2660, "IGAPS_FREEZE_IMAGE_COUNT")
    names = set()
    for row in rows:
        name = row["name"]
        require(NAME.fullmatch(name) and name not in names and row["bytes"] == 15376
                and HEX.fullmatch(row["sha256"]), "IGAPS_FREEZE_INVENTORY")
        names.add(name)
    require({item.name for item in num.iterdir()} == names | {"uscite.json"},
            "IGAPS_FREEZE_OUTPUT_SET")
    # Bounded by the exact inventory. Verify every image before opening the archive.
    files = {"binding.json": bound, "numerical-seal.json": seal, "numerical/uscite.json": inventory}
    for row in rows:
        name = row["name"]
        raw = read(num / name, 15376)[0]
        require(len(raw) == 15376 and digest(raw) == row["sha256"], "IGAPS_FREEZE_IMAGE_PIN")
        files["numerical/" + name] = raw
    require(directory(source) == root_identity and directory(num) == numerical_identity
            and directory(output.parent) == destination_identity, "IGAPS_FREEZE_ROOT_CHANGED")
    require({item.name for item in source.iterdir()} == top_names
            and {item.name for item in num.iterdir()} == names | {"uscite.json"},
            "IGAPS_FREEZE_SET_CHANGED")
    require(read(source / "binding.json", 4096)[0] == bound and
            read(source / "numerical-seal.json", 4096) == (seal, stamp) and
            read(num / "uscite.json", 1048576)[0] == inventory, "IGAPS_FREEZE_METADATA_CHANGED")
    with output.open("xb") as stream, ZipFile(stream, "w", ZIP_STORED) as archive:
        for name in sorted(files):
            archive.writestr(ZipInfo(name, (1980, 1, 1, 0, 0, 0)), files[name])
    archive = read(output, 48 * 1024 * 1024)[0]
    from io import BytesIO
    with ZipFile(BytesIO(archive)) as reopened:
        require(reopened.namelist() == sorted(files) and
                all(reopened.read(name) == value for name, value in files.items()),
                "IGAPS_FREEZE_ARCHIVE_READBACK")
    return {"archiveSha256": digest(archive), "sealSha256": digest(seal),
            "storageBindingSha256": digest(bound), "inventorySha256": digest(inventory),
            "sealedMs": stamp // 1000000, "images": len(names)}


if __name__ == "__main__":
    raw = sys.stdin.buffer.read(8193)
    require(0 < len(raw) <= 8192, "IGAPS_FREEZE_EXPECTED_LIMIT")
    print(json.dumps(freeze(*map(Path, sys.argv[1:]), decode(raw))))
