"""Join F06 header intake and numeric analysis over pinned, raw XISF originals."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import struct
import sys
import xml.etree.ElementTree as ET


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
HEADER = "archive-suitability-20261023-r1/header_reader.py"
INTAKE = "BKL051-F06-ingresso-calibrazione-controllata-20261204/ingresso.py"
NUMERIC = "BKL051-F06-curva-fotonica-controllata-20261204/curva.py"
PINS = {
    HEADER: "7c56fc19fe8838ebeab284171cbb9d95c2e95fb78a9bfe3b106f55e79c040869",
    INTAKE: "f39799ea50cb488c2f60e5027a1c5856fcaa4169a6cf5a44c6b04061fa21a818",
    NUMERIC: "49b5d05dc60581c4a1393b14affd27a9c7cb13c1f383afba0e9e5e5441d19946",
}
WIDTH, HEIGHT = 2752, 2160
PIXEL_BYTES = WIDTH * HEIGHT * 2
MAX_HEADER = 16 * 1024 * 1024
MAX_CONTAINER = MAX_HEADER + 16 + PIXEL_BYTES
XISF = "{http://www.pixinsight.com/xisf}"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(raw, expected):
    need(digest(raw) == expected, "F06_INPUT_PIN")
    return raw


def modules():
    result = {}
    for name,pin in PINS.items():
        path = BASE / name
        namespace = {"__file__":str(path)}
        exec(compile(pinned(path.read_bytes(),pin),str(path),"exec"),namespace)
        result[name] = namespace
    return result


def metadata(item):
    return item.st_dev,item.st_ino,item.st_size,item.st_mtime_ns,item.st_file_attributes,item.st_nlink


def raw_pixels(root, row, kind, expected_identity, np):
    leaf = root/row["relative"]
    need(leaf.resolve(strict=True) == leaf, "F06_RAW_SCOPE")
    before = leaf.lstat()
    need(metadata(before) == expected_identity and stat.S_ISREG(before.st_mode) and before.st_nlink == 1
         and not before.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "F06_RAW_IDENTITY")
    need(16+PIXEL_BYTES < before.st_size <= MAX_CONTAINER, "F06_RAW_CONTAINER_SIZE")
    with leaf.open("rb") as stream:
        need(metadata(os.fstat(stream.fileno())) == expected_identity, "F06_RAW_IDENTITY")
        raw = stream.read(before.st_size+1)
        need(metadata(os.fstat(stream.fileno())) == expected_identity and metadata(leaf.lstat()) == expected_identity,
             "F06_RAW_CHANGED")
    need(len(raw) == before.st_size and raw[:8] == b"XISF0100", "F06_RAW_CONTAINER")
    pinned(raw,row["fileSha256"])
    header_size,reserved = struct.unpack_from("<II",raw,8)
    end = 16 + header_size
    need(reserved == 0 and 0 < header_size <= MAX_HEADER and end+PIXEL_BYTES <= len(raw), "F06_RAW_HEADER")
    pinned(raw[:end],row["headerSha256"])
    xml = ET.fromstring(raw[16:end].decode("utf-8"))
    image_nodes = xml.findall(XISF+"Image")
    need(len(image_nodes) == 1, "F06_RAW_IMAGE_COUNT")
    layout = image_nodes[0].attrib
    need(layout.get("geometry") == f"{WIDTH}:{HEIGHT}:1" and layout.get("sampleFormat") == "UInt16"
         and layout.get("imageType") == kind and layout.get("byteOrder","little") == "little"
         and "compression" not in layout, "F06_RAW_LAYOUT")
    location = layout.get("location","").split(":")
    need(len(location) == 3 and location[0] == "attachment"
         and all(part.isascii() and part.isdecimal() for part in location[1:]), "F06_RAW_ATTACHMENT")
    offset,count = map(int,location[1:])
    need(end <= offset and count == PIXEL_BYTES and offset+count == len(raw), "F06_RAW_ATTACHMENT")
    payload_pin = digest(memoryview(raw)[offset:])
    return np.frombuffer(raw,dtype="<u2",offset=offset).reshape(HEIGHT,WIDTH),payload_pin


def run(root, sessions, plan, np, mod):
    root = root.resolve(strict=True)
    identity = {}
    previous_reader = mod[HEADER]["header"]

    def reader(record):
        leaf = Path(record["path"])
        before = metadata(leaf.lstat())
        header = previous_reader(record)
        need(metadata(leaf.lstat()) == before, "F06_HEADER_OBJECT_CHANGED")
        identity[leaf] = before
        return header

    verified = mod[INTAKE]["validate"](root=root,sessions=sessions,plan=plan,reader=reader)
    unique_pixels = set()
    fingerprints = []

    def frame(row,kind):
        values,payload_pin = raw_pixels(root,row,kind,identity[root/row["relative"]],np)
        need(payload_pin not in unique_pixels,"F06_REPEATED_PIXEL_PAYLOAD")
        unique_pixels.add(payload_pin)
        fingerprints.append(dict(headerSha256=row["headerSha256"], fileSha256=row["fileSha256"],
                                 pixelSha256=payload_pin))
        return values

    signals = []
    for session in sessions:
        packets = []
        for level in session["levels"]:
            packets.append(dict(seconds=level["seconds"],
                                flat=[tuple(frame(row,"FLAT") for row in pair) for pair in level["flatPairs"]],
                                dark=[tuple(frame(row,"DARK") for row in pair) for pair in level["darkPairs"]]))
        measure = mod[NUMERIC]["measure_session"]
        signals.append(measure(packets,fit_indices=tuple(plan["fitIndices"]),np=np,rails=(0,65535)))
        del packets
    compare = mod[NUMERIC]["compare_sessions"]
    return dict(schema="BKL051_F06_PINNED_PIXEL_ANALYSIS_V1", headerIntake=verified,
                originals=fingerprints, sessions=signals,
                independentComparisons=[compare(signals[0],value) for value in signals[1:]],
                cameraScientificallyQualified=False, admissionRequested=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root","plan","sessions","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    for name in ("plan-sha256","sessions-sha256"):
        parser.add_argument("--"+name,required=True)
    args = parser.parse_args()
    plan = json.loads(pinned(args.plan.read_bytes(),args.plan_sha256))
    sessions = json.loads(pinned(args.sessions.read_bytes(),args.sessions_sha256))
    sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    result = run(args.root,sessions,plan,np,modules())
    result["planSha256"] = args.plan_sha256
    result["sessionsSha256"] = args.sessions_sha256
    with args.out.open("x",encoding="utf-8") as file:
        json.dump(result,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
