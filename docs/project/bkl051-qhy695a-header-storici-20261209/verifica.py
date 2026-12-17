"""Compare archived camera metadata with the proposed FITS input contract."""

from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET


ENVELOPE = "c9c8a8e81d6b49bbfe52392ecbf7d0717dcb566c58f7246e323ce4daa282e004"
EXPECTED = {"INSTRUME": "695A-M", "GAIN": "15", "OFFSET": "132", "READOUTM": "Normale",
            "XBINNING": "1", "YBINNING": "1"}
COMMON = (*EXPECTED, "CAMERAID", "CCD-TEMP", "IMAGETYP", "DATE-OBS", "EXPTIME", "FILTER")
FITS_STRUCTURAL = ("NAXIS1", "NAXIS2", "BITPIX", "BSCALE", "BZERO")


def decode_header(raw, row):
    signature, length, reserved = struct.unpack_from("<8sII", raw)
    if (signature != b"XISF0100" or reserved != 0 or length+16 != row["headerByteLength"]
            or sha256(raw[:length+16]).hexdigest() != row["headerSha256"]):
        raise ValueError("Pinned XISF header differs")
    document = ET.fromstring(raw[16:length+16])
    image, = [node for node in document if node.tag.endswith("}Image")]
    if image.attrib["geometry"] != "2752:2160:1" or image.attrib["sampleFormat"] != "UInt16":
        raise ValueError("Unexpected archived sample format")
    cards = {}
    for node in image:
        if node.tag.endswith("}FITSKeyword") and node.attrib["name"] in COMMON + FITS_STRUCTURAL:
            key = node.attrib["name"]
            if key in cards:
                raise ValueError(f"Duplicated card: {key}")
            cards[key] = node.attrib["value"].strip("' ")
    if set(COMMON).difference(cards) or any(cards[key] != value for key, value in EXPECTED.items()):
        raise ValueError("Acquisition cards differ")
    times = [node.attrib["value"] for node in image if node.tag.endswith("}Property")
             and node.attrib.get("id") == "Observation:Time:Start"]
    observation_start, = times
    return cards, observation_start


def main(output, material, archive):
    pinned = material.read_bytes()
    if sha256(pinned).hexdigest() != ENVELOPE:
        raise ValueError("Frozen cohort envelope differs")
    headers = json.loads(pinned)["rows"]
    cohorts = {}
    identities = set()
    for label, archive_label, expected_count in (("BIAS", "Bias-QHY695A", 10), ("FLAT", "Gain-Intervallo", 50)):
        files = archive / f"BKL051-F06-M51-{archive_label}-20261209-XISF"
        verified = 0
        measurements = Counter()
        temperature = []
        represented_filters = Counter()
        observed_paths = set()
        for item in headers:
            row, pin = item["envelope"], item["pin"]
            if row["frameKind"] != label:
                continue
            if label == "FLAT" and row["properties"]["Observation:Object:Name"]["value"] != "Flat_M51":
                continue
            source = files / Path(pin["path"]).name
            raw = source.read_bytes()
            if len(raw) != pin["byteLength"] or sha256(raw).hexdigest() != pin["sha256"] or source in observed_paths:
                raise ValueError("Frozen file pin differs or is repeated")
            observed_paths.add(source)
            cards, time_property = decode_header(raw, row)
            if cards["IMAGETYP"] != label:
                raise ValueError("Frame class differs")
            identities.add(cards["CAMERAID"])
            parsed = datetime.fromisoformat(cards["DATE-OBS"])
            reference = datetime.fromisoformat(time_property)
            measurements["dateObsHasOffset"] += parsed.tzinfo is not None
            measurements["xisfTimeHasOffset"] += reference.tzinfo is not None
            measurements["timeWallClockMatches"] += parsed.replace(tzinfo=None) == reference.replace(tzinfo=None)
            measurements["allFITSStructuralCardsPresent"] += all(key in cards for key in FITS_STRUCTURAL)
            measurements["withinOneDegreeOfTarget"] += abs(float(cards["CCD-TEMP"])+10) <= 1
            temperature.append(float(cards["CCD-TEMP"]))
            represented_filters[cards["FILTER"]] += 1
            verified += 1
        if verified != expected_count or observed_paths != set(files.glob("*.xisf")):
            raise ValueError("Frozen cohort roster differs")
        cohorts[label] = {"filesVerified": verified, "headerCounts": measurements,
                          "temperatureMinMax": [min(temperature), max(temperature)],
                          "filters": represented_filters}
    if len(identities) != 1:
        raise ValueError("Historical camera identities differ")
    result = {"sourceEnvelopeSha256": ENVELOPE, "cohorts": cohorts, "commonSettings": EXPECTED,
              "uniqueHistoricalCamera": True, "actualEagleFITSVerified": False,
              "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
