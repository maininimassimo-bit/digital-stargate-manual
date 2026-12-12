import json
from hashlib import sha256
from pathlib import Path, PureWindowsPath
import struct
import sys
import xml.etree.ElementTree as ET


ENVELOPE = "c9c8a8e81d6b49bbfe52392ecbf7d0717dcb566c58f7246e323ce4daa282e004"
LPRO = "df1172703b5c92eb63bb198c61d5be86a62335caaa8d4d282d3c1f111dccade0"
NAMESPACE = "DigitalStarGate/BKL051/work/"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def main(work, lpro_path, runtime, output):
    sys.path.insert(0, str(runtime))
    import numpy as np

    envelope = checked(work / "calibration-descriptive-contract-author-20261027-r3/offline-evidence-r1/RESULT.json",
                       ENVELOPE)
    source = json.loads(envelope)
    previous = json.loads(checked(lpro_path, LPRO))
    groups = {"biasOctober": [], "flatMarch": []}
    for row in source["rows"]:
        meta = row["envelope"]
        fields = (meta["frameKind"], meta["dateObs"][:10], meta["filter"], meta["exposureSeconds"])
        if fields == ("BIAS", "2026-10-14", "L-Pro", "0.001"):
            groups["biasOctober"].append(row)
        elif fields == ("FLAT", "2026-03-22", "L-Pro", "2.0"):
            groups["flatMarch"].append(row)
    if any(len(group) != 10 for group in groups.values()):
        raise ValueError("Archived cohorts differ")

    def read(row, kind):
        pin, meta = row["pin"], row["envelope"]
        name = pin["path"]
        if not (name.startswith("G:/" + NAMESPACE) or name.startswith("K:/" + NAMESPACE)):
            raise ValueError("Unexpected archive namespace")
        rel = PureWindowsPath(name[3+len(NAMESPACE):])
        folder = "bias-20261014-readonly-copy-r1" if kind == "biasOctober" else "flat-candidate-readonly-copy-r1"
        if rel.parts[:3] != ("camera-workbook-provenance-20261023-r1", folder, "sources") or len(rel.parts) != 4:
            raise ValueError("Unexpected calibration file")
        raw = checked(work.joinpath(*rel.parts), pin["sha256"])
        magic, xml_length, reserved = struct.unpack_from("<8sII", raw)
        end = xml_length + 16
        if magic != b"XISF0100" or reserved != 0 or len(raw) != pin["byteLength"] or end != meta["headerByteLength"]:
            raise ValueError("XISF container differs")
        if sha256(raw[:end]).hexdigest() != meta["headerSha256"]:
            raise ValueError("XISF header pin differs")
        image, = ET.fromstring(raw[16:end]).findall(".//{*}Image")
        location = f"attachment:{meta['attachmentOffset']}:{meta['attachmentByteLength']}"
        if (image.attrib["geometry"] != "2752:2160:1" or image.attrib["location"] != location or
                image.attrib["sampleFormat"] != "UInt16" or image.get("compression") or meta["byteOrder"] != "little"):
            raise ValueError("Unexpected XISF frame layout")
        if meta["attachmentOffset"]+11888640 != len(raw):
            raise ValueError("Unexpected attachment end")
        return np.frombuffer(raw, dtype="<u2", offset=meta["attachmentOffset"]).reshape(2160,2752).astype(np.int64)

    def variance_integer(diff):
        n = diff.size
        total = int(diff.sum(dtype=np.int64))
        square = int((diff**2).sum(dtype=np.int64))
        return (n*square-total**2)/(n*(n-1))

    def windows(frame):
        return frame[:2048,:2688].reshape(16,128,21,128).transpose(0,2,1,3)

    x,y = np.meshgrid(np.arange(2752)//128,np.arange(2160)//128)
    fold = (x+y)%2 == 0
    data = {}
    maps = {}
    sigmaps = {}
    for kind, group in groups.items():
        ordered = sorted(group, key=lambda row: row["envelope"]["dateObs"])
        metrics, tiles, signal_maps = [], [], []
        for a,b in zip(ordered[::2], ordered[1::2], strict=True):
            left, right = read(a,kind), read(b,kind)
            diff = right-left
            raw = variance_integer(diff)
            if kind == "flatMarch":
                if np.any(left == 0):
                    raise ValueError("Zero numerator in fixed scale")
                ratio = right/left
                scales = [float(np.median(ratio[fold])),float(np.median(ratio[~fold]))]
                residual = right-left*np.where(fold,scales[1],scales[0])
            else:
                residual = diff
            signal = ((windows(left).mean(axis=(2,3)) + windows(right).mean(axis=(2,3)))/2).ravel()
            variances = windows(residual).var(axis=(2,3),ddof=1).ravel()
            metrics.append(dict(pair=[a["inputRef"],b["inputRef"]], rawVariance=raw,
                                residualVariance=float(residual.var(ddof=1)),
                                meanFrameLevelsADU=[float(left.mean()),float(right.mean())]))
            tiles.append(variances)
            signal_maps.append(signal)
        maps[kind] = np.median(tiles,axis=0)
        sigmaps[kind] = np.median(signal_maps,axis=0)
        data[kind] = metrics

    for a,b in zip(previous["pairs"],data["flatMarch"],strict=True):
        if (a["pair"]!=b["pair"] or a["raw"]["sampleVariance"]!=b["rawVariance"] or
                a["crossfitScaledVariance"]!=b["residualVariance"]):
            raise ValueError("Fixed L-Pro baseline did not replay")

    flat, bias = maps["flatMarch"], maps["biasOctober"]
    signal = sigmaps["flatMarch"]
    indices = np.array_split(np.argsort(signal,kind="stable"),4)
    result = dict(schema="BKL051_M51_LPRO_OCTOBER_BIAS_POSITION_CONTROL_V1", envelopeSha256=ENVELOPE,
                  lproPriorSha256=LPRO, byGroup=data, tileCount=336,
                  correlationOfPairedVarianceMaps=float(np.corrcoef(flat,bias)[0,1]),
                  correlationOfBiasVarianceWithFlatSignal=float(np.corrcoef(bias,signal)[0,1]),
                  correlationOfFlatVarianceWithFlatSignal=float(np.corrcoef(flat,signal)[0,1]),
                  quartilesByFlatSignal=[dict(flatSignalADU=float(np.median(signal[i])),
                                               flatVarianceADU2=float(np.median(flat[i])),
                                               biasVarianceADU2=float(np.median(bias[i]))) for i in indices],
                  chronology="March flats and October biases, no correction or contemporaneity claim",
                  nativeExecutions=0, physicalReadNoiseQualified=False, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
