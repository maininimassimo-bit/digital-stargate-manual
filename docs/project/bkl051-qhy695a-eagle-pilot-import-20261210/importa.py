"""Verify an Eagle pilot locally and preserve two exact copies of the input batch."""
import argparse
from hashlib import file_digest, sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import runpy
from shutil import copyfileobj
from stat import FILE_ATTRIBUTE_REPARSE_POINT
from tempfile import mkdtemp
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
PILOT = ROOT.parent / "BKL051-QHY695A-Pilota-da-FITS-20261210/prepara.py"
PILOT_PIN = "f14988daf9769f69d55c163a9921a8ae9fd05dc5937fd0b4780bd2b04c011def"
PLAN = ROOT.parent / "BKL051-QHY695A-Piano-Acquisizione-Gain-20261209/piano.json"
FIT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\.fits", re.IGNORECASE)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def marker(file):
    info = file.lstat()
    need(file.is_file() and not file.is_symlink() and info.st_nlink == 1 and
         not getattr(info, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT and
         file.resolve(strict=True) == file, "EAGLE_SOURCE_PATH")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def canonical_directory(directory):
    directory = directory.absolute()
    for component in (directory, *directory.parents):
        info = component.lstat()
        need(not component.is_symlink() and
             not getattr(info, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT, "EAGLE_DIRECTORY_LINK")
    canonical = directory.resolve(strict=True)
    need(canonical.is_dir(), "EAGLE_DIRECTORY")
    return canonical


def listing(directory):
    need(directory == canonical_directory(directory), "EAGLE_DIRECTORY_CHANGED")
    names = sorted(directory.iterdir(), key=lambda item: item.name.casefold())
    need(len(names) >= 24 and len({name.name.casefold() for name in names}) == len(names) and
         all(FIT.fullmatch(name.name) for name in names), "EAGLE_PILOT_FILES")
    return {name: marker(name) for name in names}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def copy_checked(source, target, original, expected=None):
    with source.open("rb") as reader, target.open("xb") as writer:
        copyfileobj(reader, writer, length=1024*1024)
        writer.flush()
        os.fsync(writer.fileno())
    recorded = digest(target)
    if expected is None:
        expected = digest(source)
    need(marker(source) == original and recorded == expected, "EAGLE_COPY_CHANGED")
    return recorded


def readback(directory, expected):
    need(directory.resolve(strict=True) == directory and directory.is_dir(), "EAGLE_DESTINATION_PATH")
    found = {file.name:file for file in directory.iterdir()}
    need(set(found) == set(expected), "EAGLE_EXISTING_INVENTORY")
    for leaf, pin in expected.items():
        file = found[leaf]
        before = marker(file)
        need(digest(file) == pin and marker(file) == before, "EAGLE_EXISTING_DIGEST")


def publish(stage, final, pins):
    if not os.path.lexists(final):
        try:
            stage.rename(final)
        except FileExistsError:
            pass
    readback(final, pins)
    if os.path.lexists(stage):
        need(stage.parent == final.parent and stage.name.startswith(".qhy695a-pilot-"), "EAGLE_STAGE_SCOPE")
        readback(stage, pins)
        for leaf in pins:
            (stage / leaf).unlink()
        stage.rmdir()


def ingest(source, h, k, camera_sha, start, end, step):
    source, h, k = map(canonical_directory, (source, h, k))
    need(not h.samefile(k) and not source.samefile(h) and not source.samefile(k), "EAGLE_DESTINATION_SCOPE")
    raw = PILOT.read_bytes()
    need(sha256(raw).hexdigest() == PILOT_PIN, "EAGLE_PILOT_PROGRAM_PIN")
    api = runpy.run_path(str(PILOT))
    incoming = listing(source)
    # Keep incomplete copies in their own directories and expose only a verified name.
    hstage = Path(mkdtemp(prefix=".qhy695a-pilot-", dir=h))
    pins = {file.name: copy_checked(file, hstage / file.name, snapshot) for file, snapshot in incoming.items()}
    need(listing(source) == incoming, "EAGLE_BATCH_CHANGED")
    report = api["bundle"](hstage, PLAN.read_bytes(), camera_sha, start, end, step)
    with ZipFile(BytesIO(report)) as bundle:
        manifest = bundle.read("manifest-pilota.json")
        observed = json.loads(bundle.read("riscontro-pilota.json"))
    members = [item for level in json.loads(manifest)["levels"] for role in ("flats", "darks") for item in level[role]]
    need({item["file"]:item["sha256"] for item in members} == pins and len(members) == len(pins),
         "EAGLE_FITS_MANIFEST")
    batch = "BKL051-QHY695A-Pilota-" + sha256(manifest).hexdigest()
    write(hstage/"pilota.zip", report)
    pins["pilota.zip"] = sha256(report).hexdigest()
    readback(hstage, pins)
    hfinal, kfinal = h / batch, k / batch
    for final in (hfinal, kfinal):
        if os.path.lexists(final):
            readback(final, pins)
    if not os.path.lexists(kfinal):
        kstage = Path(mkdtemp(prefix=".qhy695a-pilot-", dir=k))
        for leaf, pin in pins.items():
            source_file = hstage / leaf
            copy_checked(source_file, kstage / leaf, marker(source_file), pin)
        readback(kstage, pins)
        publish(kstage, kfinal, pins)
    publish(hstage, hfinal, pins)
    readback(kfinal, pins)
    return {"batch": batch, "copiesVerified": 2, "verifiedFITS": observed["verifiedFITS"],
            "manifestSha256": sha256(manifest).hexdigest(), "pilotZipSha256": pins["pilota.zip"],
            "cameraStarted": False, "admissionRequested": False, "pixInsightStarted": False}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--archive-h", type=Path, required=True)
    cli.add_argument("--archive-k", type=Path, required=True)
    cli.add_argument("--camera-id-sha256", required=True)
    cli.add_argument("--start", required=True)
    cli.add_argument("--end", required=True)
    cli.add_argument("--exposure-step-seconds", type=float, required=True)
    args = cli.parse_args()
    print(json.dumps(ingest(args.source, args.archive_h, args.archive_k, args.camera_id_sha256,
                            args.start, args.end, args.exposure_step_seconds)))
