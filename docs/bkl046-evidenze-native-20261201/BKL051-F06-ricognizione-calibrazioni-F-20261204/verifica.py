"""Locate controlled exposure-series candidates in the currently readable F archive."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys


HERE = Path(__file__).resolve().parent
READER = HERE.parent / "archive-suitability-20261023-r1" / "header_reader.py"
READER_PIN = "7c56fc19fe8838ebeab284171cbb9d95c2e95fb78a9bfe3b106f55e79c040869"
ROOT = Path("F:/Astrofotografia")
EXCLUDED = re.compile(r"(?<![A-Z0-9])M[\s_-]?27(?![0-9])|_UNRESOLVED", re.I)
SCIENCE = {".xisf", ".fits", ".fit", ".fts"}
HINT = re.compile(r"dark|flat|lineari|photon|emva|(?<![A-Za-z])ptc(?![A-Za-z])", re.I)
SETTINGS = ("INSTRUME", "XBINNING", "YBINNING", "GAIN", "OFFSET", "SET-TEMP")
EXPECTED = ("695A-M", "1", "1", "15", "132", "-10.0")


def stable_path(root, callback):
    queued = [root]
    files = []
    skipped = Counter()
    directories = 0
    imaged = 0
    while queued:
        folder = queued.pop()
        directories += 1
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    if EXCLUDED.search(entry.name):
                        skipped["excluded"] += 1
                        continue
                    st = entry.stat(follow_symlinks=False)
                    if st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                        skipped["reparse"] += 1
                        continue
                    if stat.S_ISDIR(st.st_mode):
                        queued.append(Path(entry.path))
                    elif stat.S_ISREG(st.st_mode) and Path(entry.name).suffix.casefold() in SCIENCE:
                        imaged += 1
                        path = Path(entry.path)
                        relative = path.relative_to(root)
                        if HINT.search(str(relative)):
                            st = path.lstat()
                            files.append(dict(path=str(path), relative=str(relative), root=str(root),
                                              bytes=st.st_size, fileID=st.st_ino, mtimeNS=st.st_mtime_ns))
        except OSError as error:
            skipped[f"directoryError:{error.winerror}"] += 1
    with ThreadPoolExecutor(max_workers=8) as pool:
        return directories, imaged, files, skipped, list(pool.map(callback, files))


def one(row, key):
    value = row["keywords"].get(key, [])
    return value[0] if len(value) == 1 else None


def inspect(row, reader, root):
    try:
        path = Path(row["path"])
        if path.resolve(strict=True) != root / row["relative"]:
            raise ValueError("outside expected directory")
        return reader(row), None
    except (OSError, ValueError, UnicodeError) as error:
        return None, getattr(error, "winerror", None) or (str(error) if isinstance(error, ValueError) else type(error).__name__)


def main():
    report = Path(sys.argv[1])
    raw = READER.read_bytes()
    if sha256(raw).hexdigest() != READER_PIN:
        raise ValueError("header reader pin")
    namespace = {"__file__": str(READER), "__name__": "f06_bound_header_reader"}
    exec(compile(raw, str(READER), "exec"), namespace)
    canonical = ROOT.resolve(strict=True)
    total, imaged, files, skipped, observed = stable_path(ROOT, lambda row: inspect(row, namespace["header"], canonical))
    failures = Counter(str(error) for _, error in observed if error is not None)
    readable = [row for row, error in observed if error is None]
    camera_types = Counter(((one(row, "INSTRUME") or "(unreported)"), (one(row, "IMAGETYP") or "(unreported)").upper())
                           for row in readable)
    march_readable = Counter((one(row, "IMAGETYP") or "(unreported)").upper() for row in readable
                             if "2026-03-21" <= (one(row, "DATE-OBS") or "")[:10] <= "2026-03-23")
    matched = [row for row in readable if tuple(one(row, field) for field in SETTINGS) == EXPECTED]
    exposures = defaultdict(Counter)
    march = Counter()
    counts = Counter()
    for row in matched:
        kind = (one(row, "IMAGETYP") or "").upper()
        counts[kind] += 1
        date = one(row, "DATE-OBS") or ""
        if "2026-03-21" <= date[:10] <= "2026-03-23":
            march[kind] += 1
        if kind != "FLAT" or not date:
            continue
        band = one(row, "FILTER")
        duration = one(row, "EXPTIME") or one(row, "EXPOSURE")
        if band is None or duration is None:
            continue
        try:
            seconds = Decimal(duration)
        except InvalidOperation:
            continue
        if seconds.is_finite() and seconds > 0:
            geometry = row["images"][0].get("geometry","") if row["images"] else \
                       "x".join(str(one(row, key) or "") for key in ("NAXIS1", "NAXIS2"))
            exposures[(date[:10],band,geometry)][seconds] += 1
    series = []
    for (date, band, geometry), buckets in sorted(exposures.items()):
        paired = [(seconds,count) for seconds,count in sorted(buckets.items()) if count >= 2]
        series.append(dict(day=date, filter=band, geometry=geometry, levels=len(buckets),
                           levelsWithIndependentPairs=len(paired),
                           paired=[{"seconds": str(seconds),"frames": count} for seconds,count in paired]))
    outcomes = dict(schema="BKL051_F06_CURRENT_F_CALIBRATION_HEADER_SURVEY_V1", directories=total, imagePaths=imaged,
                    candidates=len(files), headerReadFailures=dict(sorted(failures.items())),
                    skipped=dict(sorted(skipped.items())), matchingImages=dict(sorted(counts.items())),
                    matchingMarchImages=dict(sorted(march.items())), uniqueCandidateSeries=series,
                    readableMarchImages=dict(sorted(march_readable.items())),
                    byCameraAndType=[dict(camera=camera,type=kind,count=count)
                                     for (camera,kind),count in sorted(camera_types.items())],
                    seriesWithAtLeastThreePairedExposureLevels=sum(row["levelsWithIndependentPairs"]>=3 for row in series),
                    pixelsRead=False, nativePixInsightExecuted=False)
    raw = (json.dumps(outcomes, indent=2, sort_keys=True) + "\n").encode()
    with report.open("xb") as file:
        file.write(raw)
    if report.read_bytes() != raw:
        raise ValueError("report readback")
    print(json.dumps({key:value for key,value in outcomes.items() if key!="uniqueCandidateSeries"}))


if __name__ == "__main__":
    main()
