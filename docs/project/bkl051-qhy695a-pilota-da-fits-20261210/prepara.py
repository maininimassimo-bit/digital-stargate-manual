"""Produce the QHY695A pilot manifest and analysis from one complete FITS batch."""

import argparse
from hashlib import file_digest, sha256
from io import BytesIO
import json
import math
from pathlib import Path
import re
import runpy
import sys
from zipfile import ZipFile, ZipInfo

from astropy.io import fits


ROOT = Path(__file__).resolve().parent
DEPENDENCIES = ROOT.parent / "BKL051-QHY695A-Tempi-FITS-UTC-20261210"
PILOT_PIN = "8aa1d9959ca1732a6bd125ffb2f828567e4c637fb086cd59034c8c5a34dfe350"
READER_PIN = "4705f70e8a56c7daf5e6ffaf68ecf51f09aa439b12444c1b045bd1ab52e86690"
FITS_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\.fits", re.IGNORECASE)


def exact_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def verify_source(file, pin):
    raw = file.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError("PILOT_BATCH_SOURCE_PIN")


def marker(stat):
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


def manifest_for(directory, plan_raw, start, end, step):
    if directory.resolve(strict=True) != directory.absolute() or not directory.is_dir():
        raise ValueError("PILOT_BATCH_REQUIRES_CANONICAL_DIRECTORY")
    verify_source(DEPENDENCIES / "pilota.py", PILOT_PIN)
    verify_source(DEPENDENCIES / "analizza.py", READER_PIN)
    sys.path.insert(0, str(DEPENDENCIES))
    try:
        reader = runpy.run_path(str(DEPENDENCIES / "analizza.py"))
        pilot = runpy.run_path(str(DEPENDENCIES / "pilota.py"))
    finally:
        sys.path.remove(str(DEPENDENCIES))
    if sha256(plan_raw).hexdigest() != pilot["PLAN_SHA"]:
        raise ValueError("PILOT_PLAN_PIN")
    if not reader["timestamp"](start) < reader["timestamp"](end):
        raise ValueError("PILOT_SESSION_INTERVAL")
    if type(step) not in (int, float) or not math.isfinite(step) or step <= 0:
        raise ValueError("PILOT_EXPOSURE_STEP")

    def index():
        return sorted((file for file in directory.iterdir() if file.suffix.lower() in (".fits", ".fit", ".fts")),
                      key=lambda file: (file.name.casefold(), file.name))

    staged = index()
    snapshots, groups = {}, {}
    dimensions = json.loads(plan_raw)["settings"]["geometry"]
    minimum = 2 * dimensions[0] * dimensions[1]
    for file in staged:
        if not FITS_NAME.fullmatch(file.name):
            raise ValueError("PILOT_BATCH_FILENAME")
        before = reader["plain_file"](file)
        if not minimum <= before.st_size <= minimum + 1048576 or before.st_size % 2880:
            raise ValueError("FITS_LENGTH")
        with file.open("rb") as stream:
            header = fits.Header.fromfile(stream)
            stream.seek(0)
            pin = file_digest(stream, "sha256").hexdigest()
        if marker(before) != marker(reader["plain_file"](file)):
            raise ValueError("PILOT_BATCH_CHANGED")
        if any(header.count(card) != 1 for card in ("IMAGETYP", "EXPTIME")):
            raise ValueError("PILOT_BATCH_ROLE_OR_DURATION")
        role, duration = header["IMAGETYP"], header["EXPTIME"]
        if role not in ("FLAT", "DARK") or type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
            raise ValueError("PILOT_BATCH_ROLE_OR_DURATION")
        group = groups.setdefault(float(duration), {"flats": [], "darks": []})
        group[role.lower()+"s"].append({"file": file.name, "sha256": pin, "exposureSeconds": float(duration)})
        snapshots[file] = marker(before)

    if len(groups) < 6 or any(len(rows) != 2 for group in groups.values() for rows in group.values()):
        raise ValueError("PILOT_BATCH_MATCHED_PAIRS")
    manifest = exact_bytes({"schema": "BKL051_QHY695A_EXPOSURE_PILOT_V1", "planSha256": pilot["PLAN_SHA"],
                            "startUtc": start, "endUtc": end, "exposureStepSeconds": step,
                            "levels": [{"exposureSeconds": seconds, **rows} for seconds, rows in sorted(groups.items())]})

    def unchanged():
        if index() != staged or any(marker(reader["plain_file"](file)) != snapshots[file] for file in staged):
            raise ValueError("PILOT_BATCH_CHANGED")

    return manifest, pilot["analyse"], unchanged


def bundle(directory, plan_raw, camera_sha, start, end, step):
    manifest, analyse, unchanged = manifest_for(directory, plan_raw, start, end, step)
    report = analyse(directory, manifest, plan_raw, camera_sha)
    unchanged()
    result = BytesIO()
    with ZipFile(result, "w") as archive:
        archive.writestr(ZipInfo("manifest-pilota.json"), manifest)
        archive.writestr(ZipInfo("riscontro-pilota.json"), exact_bytes(report))
    return result.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory", "plan", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--camera-id-sha256", required=True)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--exposure-step-seconds", type=float, required=True)
    args = parser.parse_args()
    result = bundle(args.directory, args.plan.read_bytes(), args.camera_id_sha256,
                    args.start, args.end, args.exposure_step_seconds)
    with args.output.open("xb") as target:
        target.write(result)
    print(json.dumps({"zipSha256": sha256(result).hexdigest(), "written": True}))


if __name__ == "__main__":
    main()
