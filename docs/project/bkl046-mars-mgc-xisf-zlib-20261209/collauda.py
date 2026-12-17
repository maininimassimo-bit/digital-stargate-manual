"""Verify exact XISF sample recovery over the MGC raster and WCS."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET
import zlib

from astropy.io import fits
from astropy.wcs import WCS
import numpy as np

from leggi import NS, load_product


ROOT = Path(__file__).resolve().parent
DIMENSIONS = (2046, 4094)
SOURCE_FITS_PIN = "bc354fee58fc6a7841f01ef3cba34c4452d41678d3262acdf47e856e923548d1"
OFFSET = 65536


def build(header, pixel_bytes, format_name, order, compression=None, subblocks=None, checksum=None):
    root = ET.Element(NS+"xisf", version="1.0")
    image = ET.SubElement(root, NS+"Image", {"geometry": "2046:4094:1", "sampleFormat": format_name,
                          "byteOrder": order, "colorSpace": "Gray", "location": f"attachment:{OFFSET}:{len(pixel_bytes)}",
                          "checksum": sha256(pixel_bytes).hexdigest() if checksum == "fill" else "0"*64})
    image.set("checksum", "sha256:"+image.get("checksum"))
    if compression is not None:
        image.set("compression", compression)
    if subblocks is not None:
        image.set("subblocks", subblocks)
    for card in header.cards:
        if card.keyword in ("COMMENT", "HISTORY", "CONTINUE", "CHECKSUM", "DATASUM", ""):
            continue
        ET.SubElement(image, NS+"FITSKeyword", name=card.keyword, value=card.image[10:].split(" / ", 1)[0].strip())
    xml = ET.tostring(root, encoding="utf-8")
    return (struct.pack("<8sII", b"XISF0100", len(xml), 0)+xml).ljust(OFFSET, b"\0")+pixel_bytes


def main(output, decoder_path, fits_path):
    with fits_path.open("rb") as stream:
        source = stream.read()
    if sha256(source).hexdigest() != SOURCE_FITS_PIN:
        raise ValueError("Frozen FITS differs")
    header = fits.getheader(fits_path)
    product = load_product(decoder_path)
    width, height = DIMENSIONS
    axis = np.arange(width, dtype=np.float64)-1000
    plane = np.broadcast_to(axis*0.25, (height, width)).copy()
    plane[0, 1000] = -0.0
    grid = np.meshgrid(np.linspace(0, width-1, 33), np.linspace(0, height-1, 33))
    expected_sky = WCS(header, naxis=2).celestial.pixel_to_world(*grid)
    accepted = []

    def positive(label, raw, expected):
        parsed, samples = product(raw, sha256(raw).hexdigest())
        error = expected_sky.separation(WCS(parsed, naxis=2).celestial.pixel_to_world(*grid)).arcsec
        if samples.tobytes() != expected or not np.isfinite(error).all() or error.max() > 1e-6:
            raise ValueError(f"Pixels or WCS differ: {label}")
        accepted.append({"case": label, "samples": int(samples.size), "maxWcsDifferenceArcsec": float(error.max())})

    invalid = {}
    for dtype, datatype, order in (("<f4", "Float32", "little"), (">f8", "Float64", "big")):
        plain = plane.astype(dtype).tobytes()
        compressed = zlib.compress(plain, 1)
        shuffled = np.frombuffer(plain, dtype=np.uint8).reshape(-1, int(dtype[-1])).T.tobytes()
        split = len(shuffled)//3
        encoded_first = zlib.compress(shuffled[:split], 1)
        mixed = encoded_first+shuffled[split:]
        mixed_spec = f"{len(encoded_first)},{split}:{len(shuffled)-split},{len(shuffled)-split}"
        shuffled_codec = f"zlib+sh:{len(plain)}:{dtype[-1]}"
        plain_codec = f"zlib:{len(plain)}"
        positive(f"{datatype}_{order}_plain", build(header, plain, datatype, order, checksum="fill"), plain)
        positive(f"{datatype}_{order}_zlib", build(header, compressed, datatype, order, plain_codec, checksum="fill"), plain)
        positive(f"{datatype}_{order}_shuffled_mixed",
                 build(header, mixed, datatype, order, shuffled_codec, mixed_spec, "fill"), plain)
    invalid["stored_checksum"] = (build(header, compressed, datatype, order, plain_codec), "XISF_ATTACHMENT_CHECKSUM")
    invalid["truncated_stream"] = (build(header, compressed[:-1], datatype, order, plain_codec, checksum="fill"),
                                   "XISF_ZLIB_LENGTH_OR_TRAILER")
    invalid["stream_trailer"] = (build(header, compressed+b"extra", datatype, order, plain_codec, checksum="fill"),
                                 "XISF_ZLIB_LENGTH_OR_TRAILER")
    invalid["wrong_sizes"] = (build(header, mixed, datatype, order, shuffled_codec, "1,2:2,3", "fill"),
                              "XISF_SUBBLOCK_SUM")
    invalid["wrong_shuffle_width"] = (build(header, mixed, datatype, order, shuffled_codec[:-1]+"4", mixed_spec, "fill"),
                                      "XISF_SHUFFLE_DECLARATION")
    invalid["unsupported_codec"] = (build(header, compressed, datatype, order, f"zstd:{len(plain)}", checksum="fill"),
                                    "XISF_ZLIB_DECLARATION")
    rejected = {}
    for name, (payload, expected) in invalid.items():
        try:
            product(payload, sha256(payload).hexdigest())
        except ValueError as error:
            if str(error) != expected:
                raise
            rejected[name] = str(error)
        else:
            raise ValueError(f"Malformed fixture accepted: {name}")
    try:
        product(payload, "0"*64)
    except ValueError as error:
        if str(error) != "XISF_OUTPUT_PIN":
            raise
        rejected["wrong_original_pin"] = str(error)
    else:
        raise ValueError("Wrong original file pin accepted")
    report = {"fixtureAccepted": accepted, "alteredCasesRejected": rejected, "sourceFitsSha256": SOURCE_FITS_PIN,
              "readerSha256": sha256((ROOT / "leggi.py").read_bytes()).hexdigest(),
              "syntheticCompressedFiles": True, "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
