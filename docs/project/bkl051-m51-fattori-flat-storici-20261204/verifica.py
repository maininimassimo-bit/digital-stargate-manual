from array import array
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path, PureWindowsPath
import json
import struct
import sys
import xml.etree.ElementTree as ET

WORK = Path(sys.argv[1])
HISTORY = "M51-used-flat-history-20261023-r1/RESULT.json"
LOG = "M51-flat-normalization-provenance-20261023-r1/RESULT.json"
PROPOSAL = Path(sys.argv[2])
PINS = {
    "history": "5bada391f3921296e532792b555dd98a1ae2e974637f95417e34ef7397ba96d8",
    "log": "e09722dfca4c1e3910fa5a7586a2e5374b3ec8cff61479f4faFde1cd464d2ddc".lower(),
    "proposal": "8d8be8511b19eb65ba1cdb514f214646d455cecf2de92b83464dd3bd93346cc3",
}
COHORT = ("camera-workbook-provenance-20261023-r1", "flat-candidate-readonly-copy-r1", "sources")
PREFIX = ("G:\\", "DigitalStarGate", "BKL051", "work")
MAX = 65535


def digest(data):
    return sha256(data).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    if digest(raw) != pin:
        raise ValueError(f"Pin differs for {path.name}")
    return raw


def pixels(row):
    archived = row["verifiedGCopyPin"]
    original = row["currentOriginalPin"]
    if (archived["sha256"], archived["byteLength"]) != (original["sha256"], original["byteLength"]):
        raise ValueError("Historical file pins disagree")
    relative = PureWindowsPath(archived["path"]).parts
    if relative[:4] != PREFIX or relative[4:7] != COHORT or len(relative) != 8:
        raise ValueError("Unexpected archive reference")
    raw = read(WORK.joinpath(*relative[4:]), archived["sha256"])
    if len(raw) != archived["byteLength"]:
        raise ValueError("File length differs")
    magic, length, reserved = struct.unpack_from("<8sII", raw)
    xml = raw[16:16+length]
    if magic != b"XISF0100" or reserved or digest(xml) != row["header"]["sha256"]:
        raise ValueError("Unexpected XISF header")
    image, = ET.fromstring(xml).findall(".//{*}Image")
    _, offset, size = image.get("location").split(":")
    offset, size = int(offset), int(size)
    if (image.get("geometry") != "2752:2160:1" or image.get("sampleFormat") != "UInt16"
            or image.get("compression") or image.get("byteOrder", "little") != "little"
            or offset < len(xml)+16 or size != 2*2752*2160 or offset+size != len(raw)):
        raise ValueError("Unexpected XISF layout")
    result = array("H")
    result.frombytes(raw[offset:])
    if sys.byteorder != "little":
        result.byteswap()
    return result, archived["sha256"]


def measures(histogram, size):
    ordered = sorted(histogram.items())
    total = sum(v*n for v, n in ordered)
    trim = size//20
    lower_rank, upper_rank = trim, size-trim-1
    lower = upper = None
    trimmed = 0
    med = 0
    start = 0
    for value, count in ordered:
        end = start+count
        if start <= lower_rank < end:
            lower = value
        if start <= upper_rank < end:
            upper = value
        trimmed += value * max(0, min(end, upper_rank+1)-max(start, lower_rank))
        for rank in ((size-1)//2, size//2):
            if start <= rank < end:
                med += value
        start = end
    clipped = [(v,n) for v,n in ordered if MAX <= 20*v <= 19*MAX]
    return {
        "fullArithmeticMean": Fraction(total, size*MAX),
        "fullMedian": Fraction(med, 2*MAX),
        "rankTrim5PerTail": Fraction(trimmed, (size-2*trim)*MAX),
        "rankWinsor5PerTail": Fraction(trimmed+trim*(lower+upper), size*MAX),
        "rangeClip05To095": Fraction(sum(v*n for v,n in clipped), sum(n for _,n in clipped)*MAX),
    }


def main():
    history = json.loads(read(WORK/HISTORY, PINS["history"]))
    log = json.loads(read(WORK/LOG, PINS["log"]))
    proposal = json.loads(read(PROPOSAL, PINS["proposal"]))
    by_path = {row["declaredHistoricalSourcePath"]: row for row in history["rows"]}
    settings = {row["parameters"]["masterFlatPath"]: row["parameters"] for row in log["configuredCalibrationInstances"]}
    lp_refs = {entry["sha256"]: entry["inputRef"] for entry in proposal["verifiedSources"]}
    rows = []
    for event in log["historicalFlatLoadEvents"]:
        path = event["declaredFlatPath"]
        if settings[path]["flatScaleClippingFactor"] != "0.05" or settings[path]["calibrateFlat"] != "false":
            raise ValueError("Historical settings differ")
        row = by_path[path]
        a, key = pixels(row)
        factor, = event["reportedScalingFactors"]
        if factor["channel"] != 0:
            raise ValueError("Unexpected scaling channel")
        reference = Fraction(Decimal(factor["reportedDecimal"]))
        tolerance = Fraction(1, 2000000)
        estimates = {}
        for name, value in measures(Counter(a), len(a)).items():
            estimates[name] = {"value": float(value), "errorFromText": float(value-reference),
                               "withinSixDecimalRounding": abs(value-reference) <= tolerance}
        rows.append({"sourceSha256": key, "logFactor": factor["reportedDecimal"], "frameSamples": len(a),
                     "candidateLProRef": lp_refs.get(key), "estimators": estimates})
    reused = [row["candidateLProRef"] for row in rows if row["candidateLProRef"]]
    if len(rows) != len(by_path) or len(rows) != 5 or len(reused) != 1:
        raise ValueError("Historical reconciliation coverage differs")
    pair, = (pair for pair in proposal["pairs"] if reused[0] in pair)
    return {
        "schema": "BKL051_M51_HISTORICAL_FLAT_FACTOR_RECHECK_V1",
        "evidencePins": PINS,
        "rows": rows,
        "crossCheck": {"lproRawPairContainingHistoricalCalibrationInput": pair, "sharedInput": reused[0],
                       "holdoutIndependentOfHistoricalFlat": False},
        "nativeEstimatorProven": False, "nativeExecutions": 0, "scientificClosures": 0
    }


print(json.dumps(main(), sort_keys=True, indent=2, allow_nan=False))