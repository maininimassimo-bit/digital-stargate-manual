import hashlib
import json
from pathlib import Path
import struct
import sys
import uuid
import xml.etree.ElementTree as ET


PLAN_SHA256 = "51a346d4322520a77f3a1b817d71077914f68610396d025af1c7590fc68a6b34"
XML_SHA256 = "3a23f74b07ae9b2abe7e0eb4846771a5f8a6bd0dd5d101cae4bca1287ed45728"
NS = {"m": "http://www.pixinsight.com/xmars"}


def validate_intervals(blocks, payload_size):
    end = 0
    for start, compressed, padding in sorted(blocks):
        if start != end:
            raise ValueError("GAP" if start > end else "OVERLAP")
        if compressed < 1 or padding < 0:
            raise ValueError("INVALID_LENGTH")
        end = start + compressed + padding
        if end > payload_size:
            raise ValueError("PAST_EOF")
    if end != payload_size:
        raise ValueError("UNREFERENCED_TAIL")


def negative_controls():
    failures = {
        "GAP": ([(0, 3, 0), (4, 4, 0)], 8),
        "OVERLAP": ([(0, 5, 0), (4, 4, 0)], 8),
        "INVALID_LENGTH": ([(0, 0, 0)], 8),
        "PAST_EOF": ([(0, 8, 1)], 8),
        "UNREFERENCED_TAIL": ([(0, 7, 0)], 8),
    }
    validate_intervals([(5, 3, 0), (0, 4, 1)], 8)
    for code, args in failures.items():
        try:
            validate_intervals(*args)
        except ValueError as exc:
            if str(exc) != code:
                raise
        else:
            raise AssertionError(f"Missed negative control {code}")
    return list(failures)


def inspect_atlas(atlas, pin):
    file_size = atlas.stat().st_size
    with atlas.open("rb") as stream:
        if file_size != pin["byteLength"] or hashlib.file_digest(stream, "sha256").hexdigest() != pin["sha256"]:
            raise ValueError("ATLAS_PIN")
        stream.seek(0)
        magic, xml_size, reserved = struct.unpack("<8sII", stream.read(16))
        if magic != b"MARS0100" or reserved or not 0 < xml_size < 4_194_304:
            raise ValueError("ATLAS_HEADER")
        raw = stream.read(xml_size)
        payload_start = stream.tell()
    if hashlib.sha256(raw).hexdigest() != XML_SHA256:
        raise ValueError("XML_PIN")

    header = ET.fromstring(raw)
    description = header.find("m:Description", NS).attrib
    bands, ids, blocks = {}, set(), []
    for group in header.findall("m:Group", NS):
        band = group.attrib["filter"]
        if band in bands:
            raise ValueError("DUPLICATE_BAND")
        compressed_total = padding_total = number = 0
        for image in group.findall("m:Image", NS):
            tile_id = uuid.UUID(image.attrib["uuid"])
            if tile_id in ids:
                raise ValueError("DUPLICATE_TILE")
            ids.add(tile_id)
            data_nodes = image.findall("m:Data", NS)
            if len(data_nodes) != 1:
                raise ValueError("DATA_NODE_COUNT")
            data = data_nodes[0]
            subblocks = data.findall("m:Subblock", NS)
            if len(data) != 1 or len(subblocks) != 1:
                raise ValueError("SUBBLOCK_COUNT")
            subblock = subblocks[0].attrib
            item_size = int(data.attrib["itemSize"])
            width, height = (int(image.attrib[k]) for k in ("downsampledWidth", "downsampledHeight"))
            if item_size != 4 or min(width, height) <= 0 or int(subblock["uncompressedSize"]) != item_size * width * height:
                raise ValueError("SIZE_VS_DIMENSIONS")
            compressed = int(subblock["compressedSize"])
            padding = int(subblock["padSize"])
            blocks.append((int(data.attrib["offset"]), compressed, padding))
            compressed_total += compressed
            padding_total += padding
            number += 1
        bands[band] = {"tiles": number, "compressedBytesDeclared": compressed_total, "paddingBytesDeclared": padding_total}
    if len(bands) != int(description["totalGroups"]) or len(ids) != int(description["totalImages"]):
        raise ValueError("INVENTORY_MISMATCH")
    payload_size = file_size - payload_start
    validate_intervals(blocks, payload_size)
    return {
        "fileSha256": pin["sha256"],
        "xmlSha256": XML_SHA256,
        "encryptionDeclared": description["encrypted"] == "true",
        "fileBytes": file_size,
        "candidatePayloadBaseAfterXml": payload_start,
        "payloadBytes": payload_size,
        "bands": bands,
        "allDeclaredBlocksFitWithoutGapsOrOverlaps": True,
        "allDeclaredUncompressedSizesMatchDownsampledDimensions": True,
    }


def main():
    plan_path, report_path = map(Path, sys.argv[1:])
    plan_bytes = plan_path.read_bytes()
    if hashlib.sha256(plan_bytes).hexdigest() != PLAN_SHA256:
        raise ValueError("PLAN_PIN")
    pin = json.loads(plan_bytes)["mars"]
    report = inspect_atlas(Path(pin["path"]), pin)
    report.update(schema="BKL046_MARS_DR2_INTERVAL_AUDIT_V1", planSha256=PLAN_SHA256,
                  negativeControls=negative_controls(), pixelsDecoded=False,
                  nativeExecutions=0, admissionRequested=False)
    with report_path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()