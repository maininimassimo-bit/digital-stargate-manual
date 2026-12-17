"""Check whether a controlled F06 acquisition is ready for pixel analysis."""
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import re
import stat


PIN = re.compile(r"[a-f0-9]{64}")
SETTINGS = {"INSTRUME":"695A-M","XBINNING":"1","YBINNING":"1","GAIN":"15","OFFSET":"132","SET-TEMP":"-10.0"}
GEOMETRY = "2752:2160:1"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def utc(value):
    point = datetime.fromisoformat(value.replace("Z", "+00:00"))
    need(point.utcoffset() is not None, "F06_TIMEZONE")
    return point


def sha(value):
    return type(value) is str and PIN.fullmatch(value) is not None


def one(keywords, name):
    values = keywords.get(name, [])
    need(len(values) == 1, "F06_HEADER_FIELD:" + name)
    return values[0]


def validate(*, root, sessions, plan, reader):
    """The reviewed plan supplies exposure levels and permitted temporal separation."""
    root = root.resolve(strict=True)
    schedule = tuple(Decimal(level) for level in plan["exposureSeconds"])
    need(len(schedule) >= 3 and tuple(sorted(set(schedule))) == schedule and all(value > 0 for value in schedule),
         "F06_EXPOSURE_PLAN")
    need(type(plan["pairMaxSeparationSeconds"]) is int and plan["pairMaxSeparationSeconds"] > 0,
         "F06_PAIR_PLAN")
    need(type(plan["filter"]) is str and bool(plan["filter"]) and sha(plan["cameraIdentityAttestationSha256"]),
         "F06_CONFIG")
    need(type(sessions) is list and len(sessions) >= 2, "F06_INDEPENDENT_SESSIONS")
    seen_sources, seen_headers, seen_logs = set(), set(), set()
    observed = []

    for session in sessions:
        need(session["cameraIdentityAttestationSha256"] == plan["cameraIdentityAttestationSha256"],
             "F06_CAMERA_ATTESTATION")
        log = session["illuminationLogSha256"]
        need(sha(log) and log not in seen_logs, "F06_LIGHT_LOG")
        seen_logs.add(log)
        need(tuple(Decimal(row["seconds"]) for row in session["levels"]) == schedule, "F06_LEVELS_CHANGED")
        times = []
        for level in session["levels"]:
            level_times = {}
            for kind, field in (("FLAT","flatPairs"),("DARK","darkPairs")):
                need(type(level[field]) is list and bool(level[field]), "F06_PAIRS_MISSING")
                kind_times = level_times.setdefault(kind, [])
                for pair in level[field]:
                    need(type(pair) is list and len(pair) == 2, "F06_PAIR_LENGTH")
                    pair_times = []
                    for row in pair:
                        relative = Path(row["relative"])
                        need(not relative.anchor and ".." not in relative.parts and relative.suffix.lower() == ".xisf",
                             "F06_FILE_PATH")
                        path = root / relative
                        need(path.resolve(strict=True) == path, "F06_FILE_SCOPE")
                        before = path.lstat()
                        identity = (before.st_dev, before.st_ino)
                        need(stat.S_ISREG(before.st_mode) and not before.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
                             and before.st_nlink == 1 and identity not in seen_sources, "F06_DUPLICATE_OR_ALIAS")
                        seen_sources.add(identity)
                        actual = reader(dict(path=str(path), bytes=before.st_size,
                                             mtimeNS=before.st_mtime_ns, fileID=before.st_ino))
                        header_pin = actual["headerSha256"]
                        need(sha(row["headerSha256"]) and header_pin == row["headerSha256"]
                             and header_pin not in seen_headers, "F06_HEADER_PIN")
                        seen_headers.add(header_pin)
                        keywords = actual["keywords"]
                        need(all(one(keywords, name) == value for name,value in SETTINGS.items()),
                             "F06_CAMERA_SETTINGS")
                        need(actual["format"] == "XISF" and len(actual["images"]) == 1
                             and actual["images"][0].get("geometry") == GEOMETRY
                             and actual["images"][0].get("sampleFormat") == "UInt16"
                             and actual["images"][0].get("imageType") == kind, "F06_GEOMETRY")
                        need(one(keywords, "IMAGETYP") == kind and Decimal(one(keywords, "EXPTIME")) == Decimal(level["seconds"]),
                             "F06_FRAME_TYPE_OR_DURATION")
                        if kind == "FLAT":
                            need(one(keywords, "FILTER") == plan["filter"], "F06_FILTER")
                        pair_times.append(utc(one(keywords, "DATE-OBS")))
                    need(abs((pair_times[1]-pair_times[0]).total_seconds()) <= plan["pairMaxSeparationSeconds"],
                         "F06_PAIR_TIME")
                    kind_times.extend(pair_times)
                    times.extend(pair_times)
            need(all(min(abs((flat-dark).total_seconds()) for dark in level_times["DARK"])
                     <= plan["pairMaxSeparationSeconds"] for flat in level_times["FLAT"]),
                 "F06_FLAT_DARK_TIME")
        observed.append((min(times), max(times)))
    observed.sort()
    need(all(first[1] < second[0] for first,second in zip(observed, observed[1:])), "F06_SESSION_OVERLAP")
    return dict(schema="BKL051_F06_ACQUISITION_HEADER_INTAKE_V1", sessions=len(observed),
                pairedLevelsPerSession=len(schedule), fileIdentities=len(seen_sources),
                headersVerified=len(seen_headers), cameraIdentityClaimMatchesPlan=True,
                pixelsRead=False, scientificQualified=False, admissionRequested=False)
