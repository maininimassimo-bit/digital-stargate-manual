"""Verify historical bias differences and compare their ADU scale to the F06 flat series."""
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import runpy
import struct
import sys
import xml.etree.ElementTree as ET

import numpy as np


ROOT = Path(__file__).resolve().parent
ORACLE = ROOT.parent / "BKL051-F06-M51-Oracolo-Intero-20261209"
ORACLE_SOURCE = "822fbeca447c362a2ddb456aaddf03eca39108711d8ff7ba3fc2ec6d626d3873"
ORACLE_REPORT = "bb0cdf2155e0965fa83c8fe8c36f7fda0c2fbe487d2b24a13a956cf8137d650d"
PROTOCOL = "c349ff08b14eb1954cd19ebf48eaf8067cc6571a73fd2e485511d6b5cb09d8c3"
SETTINGS = ("CAMERAID", "GAIN", "OFFSET", "READOUTM")
HISTORICAL_FOLDER = Path("G:/DigitalStarGate/BKL051/work/camera-workbook-provenance-20261023-r1/"
                         "bias-20261014-readonly-copy-r1/sources")


def frame_settings(raw, envelope):
    head = ET.fromstring(raw[16:envelope["headerByteLength"]])
    keys = [node for node in head.iter() if node.tag.rsplit("}", 1)[-1] == "FITSKeyword"
            and node.get("name") in SETTINGS]
    keywords = {node.attrib["name"]: node.attrib["value"].strip("'") for node in keys}
    if len(keys) != len(SETTINGS) or set(keywords) != set(SETTINGS):
        raise ValueError("Missing or repeated sensor setting")
    props = envelope["properties"]
    keys = ("Instrument:Camera:Name", "Instrument:Camera:XBinning", "Instrument:Camera:YBinning")
    return tuple(keywords[key] for key in SETTINGS) + tuple(props[key]["value"] for key in keys)


def decode_bias(raw, metadata):
    signature, length, reserved = struct.unpack_from("<8sII", raw)
    if (signature != b"XISF0100" or reserved != 0 or 16+length != metadata["headerByteLength"]
            or sha256(raw[:16+length]).hexdigest() != metadata["headerSha256"]):
        raise ValueError("Bias header differs")
    image, = [node for node in ET.fromstring(raw[16:16+length]) if node.tag.endswith("}Image")]
    attr = image.attrib
    width, height, channels = map(int, attr["geometry"].split(":"))
    location, offset, size = attr["location"].split(":")
    offset, size = int(offset), int(size)
    if ([width, height, channels] != metadata["geometry"] or channels != 1
            or attr["sampleFormat"] != "UInt16" or metadata["sampleFormat"] != "UInt16"
            or attr["imageType"] != "BIAS" or attr["colorSpace"] != "Gray" or "compression" in attr
            or location != "attachment" or offset < 16+length or offset != metadata["attachmentOffset"]
            or size != metadata["attachmentByteLength"] or size != 2*width*height
            or offset+size != len(raw) or metadata["byteOrder"] != "little"):
        raise ValueError("Bias pixel attachment differs")
    return np.frombuffer(raw, dtype="<u2", count=width*height, offset=offset).reshape(height, width)


def rms(frame):
    return {"pixels": frame.size, "differenceMeanAdu": float(frame.mean()),
            "singleFrameEquivalentRmsAdu": sqrt(float(frame.var(ddof=1))/2)}


def measure(group, load):
    results = []
    seen = set()
    for pair in group["pairs"]:
        frames = [load(name, digest) for name, digest in zip(pair["inputRefs"], pair["sourceSha256"], strict=True)]
        if seen.intersection(pair["inputRefs"]):
            raise ValueError("Repeated input in pair matrix")
        seen.update(pair["inputRefs"])
        frame = np.subtract(*frames, dtype=np.int32)
        height, width = (dimension//2 for dimension in frame.shape)
        quadrants = (frame[:height, :width], frame[:height, width:], frame[height:, :width], frame[height:, width:])
        results.append({"pairRef": pair["pairRef"], "inputRefs": pair["inputRefs"],
                        "fullFrame": rms(frame), "quadrants": [rms(tile) for tile in quadrants]})
    if len(results) != 5 or seen != set(group["allInputRefs"]) or len(seen) != 10:
        raise ValueError("Frozen cohort differs")
    return results


def main(output, material_root, bias_root):
    if sha256((ROOT / "PROTOCOLLO.md").read_bytes()).hexdigest() != PROTOCOL:
        raise ValueError("Pinned protocol differs")
    oracle_path = ORACLE / "verifica.py"
    if sha256(oracle_path.read_bytes()).hexdigest() != ORACLE_SOURCE:
        raise ValueError("Pinned decoder differs")
    oracle = runpy.run_path(str(oracle_path))
    pinned, decode = (oracle[name] for name in ("pinned", "decode"))
    prior = json.loads(pinned(ORACLE / "riscontro.json", ORACLE_REPORT))
    design, custody, envelope = (json.loads(pinned(material_root / "material" / name, prior["sourcePins"][name]))
                                 for name in ("calibration-pair-design.json", "custody.json", "calibration-envelope.json"))
    bias, = [group for group in design["groups"] if group["groupRef"] == "CAL-SERIES-00"]
    flat, = [group for group in design["groups"] if group["groupRef"] == "CAL-SERIES-04"]
    if (bias["frameKind"], flat["frameKind"], bias["filter"], flat["filter"]) != ("BIAS", "FLAT", "L-Pro", "L-Pro"):
        raise ValueError("Unexpected calibration classes")
    copies = {row["inputRef"]: row for row in custody["copies"]}
    headers = {row["inputRef"]: row for row in envelope["rows"]}
    settings = set()

    def load(name, digest):
        row = headers[name]
        source = Path(row["pin"]["path"])
        metadata = row["envelope"]
        if name in bias["allInputRefs"]:
            if source.parent != HISTORICAL_FOLDER or row["pin"]["sha256"] != digest or metadata["frameKind"] != "BIAS":
                raise ValueError("Bias source binding differs")
            source = bias_root / source.name
        else:
            copy = copies[name]
            source = Path(copy["path"])
            if source.parent != material_root / "inputs" or copy["sha256"] != digest or metadata["frameKind"] != "FLAT":
                raise ValueError("F06 flat source binding differs")
        raw = pinned(source, digest)
        if len(raw) != row["pin"]["byteLength"]:
            raise ValueError("Input file size differs")
        image = decode_bias(raw, metadata) if metadata["frameKind"] == "BIAS" else decode(raw, metadata)
        settings.add(frame_settings(raw, metadata))
        return image

    measured = {label: measure(group, load) for label, group in (("bias", bias), ("flat", flat))}
    if len(settings) != 1:
        raise ValueError("Sensor acquisition settings differ")
    (_, gain, offset, mode, camera, bin_x, bin_y), = settings
    for pair, reference in zip(measured["flat"], prior["pairs"], strict=True):
        moment = reference["regions"][0]["difference"]
        n = pair["fullFrame"]["pixels"]
        expect = sqrt((moment["sumSquaresAdu2"] - moment["sumAdu"]**2/n)/(n-1)/2)
        if (pair["pairRef"], pair["inputRefs"]) != (reference["pairRef"], reference["inputRefs"]) or not np.isclose(
                pair["fullFrame"]["singleFrameEquivalentRmsAdu"], expect, rtol=1e-12, atol=0):
            raise ValueError("Flat integer reference differs")

    stats = {label: [float(value) for value in np.quantile(
        [row["fullFrame"]["singleFrameEquivalentRmsAdu"] for row in rows], [0, 0.5, 1])]
             for label, rows in measured.items()}
    ages = {label: [group["acquisitionDate"], group["exposureSeconds"]]
            for label, group in (("bias", bias), ("flat", flat))}
    report = {"measurements": measured, "rmsAduMinMedianMax": stats, "dateAndExposureSeconds": ages,
              "settings": {"sameCameraIdentifier": True, "cameraModel": camera, "gainSetting": gain,
                           "offsetSetting": offset, "readoutMode": mode, "binning": [int(bin_x), int(bin_y)]},
              "biasOverFlatMedianVariance": (stats["bias"][1]/stats["flat"][1])**2,
              "protocolSha256": PROTOCOL, "oracleReceiptSha256": ORACLE_REPORT, "nativeExecutions": 0,
              "scientificAcceptance": False, "readNoiseElectronsQualified": False, "gainCalibrated": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
