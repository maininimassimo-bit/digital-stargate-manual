"""Locate pre-FLAT02 XISF products by the historic receipt pins."""
import collections
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import BadZipFile, ZipFile

PINS = {
    "flat01Mean": ("af04e5fd267707c4bea15e618085bff5b5899da4ea2dac17e5c75b077e267daa", 47684256),
    "flat01Variance": ("f4c9e14522c8019eb935cc4f61dd6ff73c31ae4d6db8d6b54d122ab6fd1297e2", 47684256),
    "biasMean": ("209e7eff45f78678edd1f845bf294eb6091d5aaaa7fe6a8ff6255472b3a97975", 47684256),
    "biasVariance": ("985e3443535a248cb1419332a185491bab67a2817cf64726eb4ff6eeae11b8c3", 47684256),
    "biasPixelCheck": ("443fad8f33072507589521927db3890ec1b85df52068d7be005b574176767708", 52704),
    "flat01PixelCheck": ("0d5feb50baa604785b136c435157830e90de9f26c071ef034639a967c574393e", 53103),
}
OPERATIONS = ("6985cea31f0cf889a1b3c8a4fdd31847", "e477b5047e0a56548493848555130d2e")


def wanted_filename(name, length):
    leaf = name.casefold().rsplit("/", 1)[-1]
    return (any(op in name for op in OPERATIONS) and leaf.endswith((".xisf", "calibration-full-pixel-check.json"))
            or length in {x[1] for x in PINS.values()})


def search(root, docket, extra_roots):

    matches, candidates = collections.defaultdict(list), collections.Counter()
    counts = collections.Counter()
    errors = []

    def record(raw, trail):
        h = hashlib.sha256(raw).hexdigest()
        candidate = (h, len(raw))
        for key, identity in PINS.items():
            if candidate == identity:
                matches[key].append(trail)
        for op in OPERATIONS:
            if any(op in name.casefold() for name in trail):
                candidates[Path(trail[-1]).name] += 1

    def inspect(zip_file, lineage, depth):
        for member in zip_file.infolist():
            if member.is_dir():
                continue
            if wanted_filename(member.filename, member.file_size):
                try:
                    record(zip_file.read(member), [*lineage, member.filename])
                    counts["candidateMembersRead"] += 1
                except (OSError, RuntimeError, BadZipFile, NotImplementedError):
                    errors.append([*lineage, member.filename])
            if (depth < 2 and member.filename.casefold().endswith(".zip") and
                22 <= member.file_size <= 256 * 1024 * 1024):
                try:
                    with ZipFile(BytesIO(zip_file.read(member))) as inside:
                        counts["nestedArchivesRead"] += 1
                        inspect(inside, [*lineage, member.filename], depth+1)
                except (OSError, RuntimeError, BadZipFile, NotImplementedError):
                    errors.append([*lineage, member.filename])

    roots = [root / "archives", *extra_roots]
    archives = {p for parent in roots if parent.is_dir() for p in parent.glob("*.zip")}
    for name in ("calibration-r6-completed-evidence-gate-20261027-r1",
                 "calibration-flat01-completed-evidence-gate-20261027-r1",
                 "DSG-Shared-BKL051-archivio-R3-20261120"):
        archives.update((root / "work" / name).glob("*.zip"))
    for path in sorted(archives):
        try:
            with ZipFile(path) as archive:
                counts["outerArchivesRead"] += 1
                inspect(archive, [str(path)], 0)
        except (OSError, BadZipFile):
            errors.append([str(path)])
    stage = root / "work/BKL051-F06-dipendenze-storiche-disponibilita-20261206/ricostruzione/objects"
    for digest, size in PINS.values():
        cached = stage / digest
        if cached.is_file() and cached.stat().st_size == size:
            record(cached.read_bytes(), [str(cached)])
    result = dict(schema="BKL051_CAL_00_01_HISTORICAL_MAP_SEARCH_V1", pins=PINS, coverage=counts,
                  selectedCandidateNames=candidates, exactObjectsFound=sorted(matches),
                  archiveReadErrors=len(errors), recoveredNativeMaps=sum(k in matches for k in ("biasMean", "biasVariance", "flat01Mean", "flat01Variance")))
    for name, value in (("riscontro.json", result), ("mappa-locale.json", matches), ("errori-locali.json", errors)):
        with (docket/name).open("x", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(value, indent=2) + "\n")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    search(Path(sys.argv[1]), Path(sys.argv[2]), [Path(s) for s in sys.argv[3:]])
