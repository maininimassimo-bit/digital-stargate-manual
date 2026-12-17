from datetime import datetime
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).parent
MATERIAL = Path("O:/BKL051-M51-F06-materiale-20261204")
MATERIAL_SHA = "c4a89d5fa979de38ac264d8cf619c44204cc35fdfc6fe7bd353d73a1bc1e8120"
ORACLE_SHA = "3f61d1de0dfded2cbd62a8dc741548809ae8f68ab68ed5afa0bf26f5ccf6f155"
RUNTIME = Path("O:/BKL046-ACS-WFC-runtime-7.2.0")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, pin):
    raw = Path(path).read_bytes()
    need(sha256(raw).hexdigest() == pin, f"PIN:{Path(path).name}")
    return raw


def bound_json(entry):
    raw = pinned(entry["path"], entry["sha256"])
    need(len(raw) == entry["byteLength"], "BOUND_LENGTH")
    return json.loads(raw)


def stable_write(path, data):
    raw = (json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if path.exists():
        need(raw == path.read_bytes(), f"EXISTING_REPORT_DIFFERS:{path.name}")
    else:
        with path.open("xb") as file:
            file.write(raw)
    return sha256(raw).hexdigest()


def pixels(np, row, copy):
    need(row["sha256"] == copy["sha256"] and row["byteLength"] == copy["byteLength"], "PAYLOAD_BINDING")
    raw = pinned(copy["path"], copy["sha256"])
    need(len(raw) == row["byteLength"] and raw[:8] == b"XISF0100", "XISF_SIGNATURE")
    header_size, reserved = struct.unpack_from("<II", raw, 8)
    end = 16 + header_size
    need(reserved == 0 and end == row["headerByteLength"]
         and sha256(raw[:end]).hexdigest() == row["headerSha256"], "XISF_HEADER")
    namespace = "{http://www.pixinsight.com/xisf}"
    images = ET.fromstring(raw[16:end]).findall(namespace + "Image")
    need(len(images) == 1, "XISF_IMAGE_COUNT")
    attrs = images[0].attrib
    width, height, planes = row["geometry"]
    need(attrs["geometry"] == f"{width}:{height}:{planes}" and planes == 1
         and attrs["sampleFormat"] == row["sampleFormat"] == "UInt16"
         and attrs.get("byteOrder", "little") == row["byteOrder"] == "little"
         and "compression" not in attrs and attrs["imageType"] == "FLAT", "XISF_LAYOUT")
    offset, length = row["attachmentOffset"], row["attachmentByteLength"]
    need(attrs["location"] == f"attachment:{offset}:{length}" and end <= offset
         and length == 2 * width * height and offset + length == len(raw), "XISF_ATTACHMENT")
    image = np.frombuffer(raw, dtype="<u2", count=width*height, offset=offset).reshape(height, width)
    return image


def sums(a, b, np):
    n = a.size
    x = a.astype(np.int64)
    y = b.astype(np.int64)
    return n, int(x.sum()), int(y.sum()), int((x*x).sum()), int((y*y).sum()), int((x*y).sum())


def metrics(moment, outside=None):
    n, sx, sy, sqx, sqy, cross = moment
    denominator = n * (n - 1)
    centered_x = n*sqx - sx*sx
    centered_y = n*sqy - sy*sy
    covariance = n*cross - sx*sy
    variance_difference = Fraction(centered_x + centered_y - 2*covariance, denominator)
    result = {"meanLeft": float(Fraction(sx,n)), "meanRight": float(Fraction(sy,n)),
              "scaleShiftPpm": float(Fraction((sy-sx)*10**6,sx)),
              "unscaledDifferenceSampleVarianceAdu2": float(variance_difference)}
    if outside is not None:
        _, tx, ty, *_ = outside
        # The scale is fit on the full-frame complement of the reported region.
        scale = Fraction(tx,ty)
        scaled_variance = (centered_x + scale*scale*centered_y - 2*scale*covariance) / denominator
        residual = Fraction(10**6)*(Fraction(sy*tx,sx*ty)-1)
        result["relativeMismatchAfterOutsideScalePpm"] = float(residual)
        result["scaledDifferenceSampleVarianceAdu2"] = float(scaled_variance)
    return result


def main():
    report = Path(sys.argv[1])
    material = json.loads(pinned(MATERIAL/"material.json", MATERIAL_SHA))
    oracle_path = Path("O:/BKL051-M51-F06-oracolo-coppie-con-custodia-20261204/riscontro.json")
    oracle = json.loads(pinned(oracle_path, ORACLE_SHA))
    design = bound_json(material["calibrationPairDesign"])
    snapshot = bound_json(material["snapshot"])
    custody = bound_json(material["f06Storage"]["custody"])
    group = next(row for row in design["groups"] if row["groupRef"] == material["selectedGroupRef"])
    keys = group["allInputRefs"]
    refs = {row["inputRef"]: row for row in snapshot["rows"]}
    copies = {row["inputRef"]: row for row in custody["copies"]}
    planned = {tuple(row["inputRefs"]) for row in group["pairs"]}
    need(planned == {tuple(row["inputRefs"]) for row in oracle["comparisonByPair"]}, "FROZEN_PAIRS")
    need(len(keys) == len(set(keys)) == len(copies) == 10 and set(keys) <= refs.keys(), "INPUT_SCOPE")
    regions = design["requiredPredeclaredRegions"]
    width,height,planes = refs[keys[0]]["geometry"]
    need(len(regions) == 9 and all(0 <= r["x"] < r["x"]+r["width"] <= width
        and 0 <= r["y"] < r["y"]+r["height"] <= height for r in regions), "REGION_SCOPE")
    plan = {"materialSha256":MATERIAL_SHA, "priorOracleSha256":ORACLE_SHA, "group":group["groupRef"],
            "pairs":[list(pair) for pair in combinations(keys,2)], "frozenDesignPairs":sorted(planned),
            "regions":regions,"regionScaleEstimatedOnComplement":True,
            "noClippingOrOutlierRemoval":True,"calibrationParametersEstimated":False,
            "interpretation":"DESCRIPTIVE_SINGLE_FLAT_SEQUENCE_ONLY"}
    plan_pin=stable_write(HERE/"protocollo.json",plan)
    sys.path.insert(0,str(RUNTIME))
    import numpy as np
    images = {key:pixels(np,refs[key],copies[key]) for key in keys}
    dates = {key:datetime.fromisoformat(refs[key]["dateObs"]) for key in keys}
    rows = []
    for left,right in combinations(keys,2):
        a,b = images[left],images[right]
        full = sums(a,b,np)
        regional = {}
        for region in regions:
            x,y = region["x"],region["y"]
            region_slice = np.s_[y:y+region["height"],x:x+region["width"]]
            moment = sums(a[region_slice],b[region_slice],np)
            outside = tuple(x-y for x,y in zip(full,moment,strict=True))
            regional[region["regionRef"]] = metrics(moment,outside)
        rows.append({"pair":[left,right],"inFrozenDesign":(left,right) in planned,
                     "separationSeconds":(dates[right]-dates[left]).total_seconds(),
                     "fullFrame":metrics(full),"regions":regional})
    need(len(rows) == 45 and sum(row["inFrozenDesign"] for row in rows) == 5, "PAIR_SCOPE")
    stable_write(report, {"planSha256":plan_pin, "rows":rows,
                          "qualifiedNullControls":0,"nativeAdmissionRequested":False,"scientificClosures":0})


if __name__ == "__main__":
    main()