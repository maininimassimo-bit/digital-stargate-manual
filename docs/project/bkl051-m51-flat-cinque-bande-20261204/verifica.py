import json
from hashlib import sha256
from pathlib import Path, PureWindowsPath
import struct
import sys
import xml.etree.ElementTree as ET


ENVELOPE = "c9c8a8e81d6b49bbfe52392ecbf7d0717dcb566c58f7246e323ce4daa282e004"
LPRO_PRIOR = "df1172703b5c92eb63bb198c61d5be86a62335caaa8d4d282d3c1f111dccade0"
FILTERS = {"Blu":"2.52041", "Green":"2.80102", "HA 7nm":"27.33291", "L-Pro":"2.0", "Red":"15.0"}
OLD_NAMESPACE = "G:/DigitalStarGate/BKL051/work/"
NEW_NAMESPACE = "K:/DigitalStarGate/BKL051/work/"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def main(work, lpro_report, runtime, output):
    sys.path.insert(0, str(runtime))
    import numpy as np

    envelope = checked(work / "calibration-descriptive-contract-author-20261027-r3/offline-evidence-r1/RESULT.json",
                       ENVELOPE)
    source = json.loads(envelope)
    lpro = json.loads(checked(lpro_report, LPRO_PRIOR))
    groups = {name: [] for name in FILTERS}
    for row in source["rows"]:
        meta = row["envelope"]
        if meta["frameKind"] != "FLAT" or not meta["dateObs"].startswith("2026-03-22"):
            continue
        band = meta["filter"]
        if FILTERS[band] != meta["exposureSeconds"]:
            raise ValueError("Archived exposure scope differs")
        groups[band].append(row)
    if any(len(group) != 10 for group in groups.values()):
        raise ValueError("M51 cohort differs")

    def read(row):
        pin = row["pin"]
        e = row["envelope"]
        name = pin["path"]
        if name.startswith(OLD_NAMESPACE):
            name = name[len(OLD_NAMESPACE):]
        elif name.startswith(NEW_NAMESPACE):
            name = name[len(NEW_NAMESPACE):]
        else:
            raise ValueError("Unexpected archive namespace")
        rel = PureWindowsPath(name)
        if rel.parts[:3] != ("camera-workbook-provenance-20261023-r1",
                             "flat-candidate-readonly-copy-r1", "sources") or len(rel.parts) != 4:
            raise ValueError("Unexpected input root")
        raw = checked(work.joinpath(*rel.parts), pin["sha256"])
        magic, xml_length, reserved = struct.unpack_from("<8sII", raw)
        end = xml_length + 16
        if magic != b"XISF0100" or reserved != 0 or len(raw) != pin["byteLength"] or end != e["headerByteLength"]:
            raise ValueError("XISF container differs")
        if sha256(raw[:end]).hexdigest() != e["headerSha256"]:
            raise ValueError("XISF header pin differs")
        image, = ET.fromstring(raw[16:end]).findall(".//{*}Image")
        location = f"attachment:{e['attachmentOffset']}:{e['attachmentByteLength']}"
        if (image.attrib["geometry"] != "2752:2160:1" or image.attrib["location"] != location or
                image.attrib["sampleFormat"] != "UInt16" or image.get("compression") or e["byteOrder"] != "little"):
            raise ValueError("Unexpected XISF frame layout")
        if e["attachmentOffset"]+11888640 != len(raw):
            raise ValueError("Unexpected attachment end")
        return np.frombuffer(raw, dtype="<u2", offset=e["attachmentOffset"]).reshape(2160,2752).astype(np.int64)

    def variance_integer(diff):
        n = diff.size
        total = int(diff.sum(dtype=np.int64))
        square = int((diff**2).sum(dtype=np.int64))
        return (n*square-total**2)/(n*(n-1))

    def windows(frame):
        return frame[:2048,:2688].reshape(16,128,21,128).transpose(0,2,1,3)

    x,y = np.meshgrid(np.arange(2752)//128,np.arange(2160)//128)
    mask = (x+y)%2 == 0
    data = {}
    for band, group in groups.items():
        ordered = sorted(group, key=lambda row: row["envelope"]["dateObs"])
        metrics = []
        for a,b in zip(ordered[::2], ordered[1::2], strict=True):
            left, right = read(a), read(b)
            if np.any(left == 0):
                raise ValueError("Zero input for fixed-ratio diagnostic")
            raw = variance_integer(right-left)
            ratio = right / left
            alpha = [float(np.median(ratio[mask])),float(np.median(ratio[~mask]))]
            normalized = right - left*np.where(mask,alpha[1],alpha[0])
            region_signal = ((windows(left).mean(axis=(2,3)) + windows(right).mean(axis=(2,3)))/2).ravel()
            region_variance = windows(normalized).var(axis=(2,3),ddof=1).ravel()
            spatial = np.argsort(region_signal,kind="stable")
            indices = np.array_split(spatial,4)
            scaled = float(normalized.var(ddof=1))
            metrics.append(dict(pair=[a["inputRef"],b["inputRef"]],
                                rawVariance=raw, scaledVariance=scaled, changePp=100*(scaled/raw-1),
                                illuminationRatios=alpha,
                                railCounts=[dict(zero=int((frame==0).sum()),maximum=int((frame==65535).sum()))
                                            for frame in (left,right)],
                                blockSpatialTrend=[dict(meanAdU=float(np.median(region_signal[i])),
                                                        varianceAdU2=float(np.median(region_variance[i])))
                                                   for i in indices]))
        data[band] = dict(exposureSeconds=FILTERS[band], metrics=metrics)
    for old,new in zip(lpro["pairs"],data["L-Pro"]["metrics"],strict=True):
        if (old["pair"]!=new["pair"] or old["raw"]["sampleVariance"]!=new["rawVariance"] or
                old["crossfitScaledVariance"]!=new["scaledVariance"]):
            raise ValueError("Existing L-Pro comparison differs")
    result = dict(schema="BKL051_M51_FIVE_FILTER_PAIR_DIAGNOSTICS_V1", envelopeSha256=ENVELOPE,
                  lproPriorSha256=LPRO_PRIOR, frames=50, pairs=25, completeBlocksPerPair=336, bands=data,
                  observationalUnitQualified=False, biasDarkMatched=False, physicalGainQualified=False,
                  readNoiseQualified=False, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
