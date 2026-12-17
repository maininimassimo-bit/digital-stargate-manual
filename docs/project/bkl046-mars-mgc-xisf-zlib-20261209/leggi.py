"""Extend the pinned diagnostic reader with bounded zlib XISF attachments."""
from hashlib import sha256
from pathlib import Path
import re
import runpy
import struct
import xml.etree.ElementTree as ET
import zlib

import numpy as np


OLD_READER_PIN = "fb26ff677fa92babc1e9450b13e54420fd03fab385d53c2a49da52c20cbb5126"
NS = "{http://www.pixinsight.com/xisf}"
HEADER_LIMIT = 1024**2
ATTACHMENT = re.compile(r"attachment:([0-9]{1,12}):([0-9]{1,12})")
SHA = re.compile(r"sha-?256:([a-fA-F0-9]{64})")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def one_zlib_block(blob, length):
    if len(blob) == length:
        return blob
    try:
        stream = zlib.decompressobj()
        data = stream.decompress(blob, length+1)
    except zlib.error as error:
        raise ValueError("XISF_ZLIB_STREAM") from error
    require(len(data) == length and stream.eof and not stream.unused_data and not stream.unconsumed_tail,
            "XISF_ZLIB_LENGTH_OR_TRAILER")
    return data


def decode_attached(blob, uncompressed_size, spec, item_size):
    if spec is None:
        blocks = [(len(blob), uncompressed_size)]
    else:
        require(re.fullmatch(r"[0-9]{1,12},[0-9]{1,12}(?::[0-9]{1,12},[0-9]{1,12})*", spec) is not None,
                "XISF_SUBBLOCK_SYNTAX")
        blocks = [tuple(map(int, item.split(","))) for item in spec.split(":")]
    require(all(stored > 0 and decoded > 0 for stored, decoded in blocks)
            and sum(stored for stored, _ in blocks) == len(blob)
            and sum(decoded for _, decoded in blocks) == uncompressed_size, "XISF_SUBBLOCK_SUM")
    parts = bytearray(uncompressed_size)
    start = end = 0
    for stored, decoded in blocks:
        parts[end:end+decoded] = one_zlib_block(blob[start:start+stored], decoded)
        start += stored
        end += decoded
    if item_size is None:
        return parts
    return np.frombuffer(parts, dtype=np.uint8).reshape(item_size, -1).T.tobytes()


def rewrap(raw, dimensions):
    require(len(raw) >= 16, "XISF_SIGNATURE")
    signature, length, reserved = struct.unpack_from("<8sII", raw)
    require(signature == b"XISF0100" and reserved == 0, "XISF_SIGNATURE")
    require(1 <= length <= HEADER_LIMIT and length+16 <= len(raw), "XISF_HEADER_LENGTH")
    xml = raw[16:16+length]
    require(b"<!DOCTYPE" not in xml.upper() and b"<!ENTITY" not in xml.upper(), "XISF_XML_DTD")
    root = ET.fromstring(xml)
    images = root.findall(NS+"Image")
    require(root.tag == NS+"xisf" and root.get("version") == "1.0" and len(images) == 1, "XISF_IMAGES")
    image = images[0]
    codec = image.get("compression")
    if codec is None:
        require(image.get("subblocks") is None, "XISF_SUBBLOCKS_WITHOUT_COMPRESSION")
        return raw
    width, height = dimensions
    require(image.get("geometry") == f"{width}:{height}:1", "XISF_GEOMETRY")
    width_bytes = {"Float32": 4, "Float64": 8}.get(image.get("sampleFormat"))
    require(width_bytes is not None, "XISF_SAMPLE_FORMAT")
    expected = width*height*width_bytes
    policy = re.fullmatch(r"(zlib(?:\+sh)?):([0-9]{1,12})(?::([0-9]{1,2}))?", codec)
    require(policy is not None and int(policy[2]) == expected, "XISF_ZLIB_DECLARATION")
    shuffling = policy[1].endswith("+sh")
    require((policy[3] is not None) == shuffling, "XISF_SHUFFLE_DECLARATION")
    if shuffling:
        require(int(policy[3]) == width_bytes, "XISF_SHUFFLE_DECLARATION")
    location = ATTACHMENT.fullmatch(image.get("location", ""))
    require(location is not None, "XISF_LOCATION")
    offset, size = map(int, location.groups())
    require(16+length <= offset and 0 < size and offset+size <= len(raw), "XISF_BLOCK_BOUNDS")
    checksum = image.get("checksum")
    blob = memoryview(raw)[offset:offset+size]
    if checksum is not None:
        match = SHA.fullmatch(checksum)
        require(match is not None and sha256(blob).hexdigest() == match[1].lower(), "XISF_ATTACHMENT_CHECKSUM")
    pixels = decode_attached(blob, expected, image.get("subblocks"), width_bytes if shuffling else None)
    for key in ("compression", "subblocks", "checksum"):
        image.attrib.pop(key, None)
    # This representation is private to the old reader. Keep the original file and its pin.
    padding_end = 16+HEADER_LIMIT
    image.set("location", f"attachment:{padding_end}:{expected}")
    head = ET.tostring(root, encoding="utf-8")
    require(len(head) <= HEADER_LIMIT, "XISF_REWRAPPED_HEADER_LENGTH")
    return struct.pack("<8sII", signature, len(head), 0) + head.ljust(HEADER_LIMIT, b"\0") + pixels


def load_product(path):
    path = Path(path)
    require(sha256(path.read_bytes()).hexdigest() == OLD_READER_PIN, "XISF_READER_PIN")
    tools = runpy.run_path(str(path))
    dimensions = tools["WIDTH"], tools["HEIGHT"]

    def product(raw, expected_sha256):
        require(sha256(raw).hexdigest() == expected_sha256.lower(), "XISF_OUTPUT_PIN")
        return tools["product"](rewrap(raw, dimensions))

    return product
