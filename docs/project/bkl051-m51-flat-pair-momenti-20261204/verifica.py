import json
from hashlib import sha256
from pathlib import Path, PureWindowsPath
import struct
import sys
import xml.etree.ElementTree as ET


PROPOSAL_PIN = "e2dd87770515d0a488205572914721e4e6cb628f195a4ae2319ab81831a10785"
NAMESPACE = "K:/DigitalStarGate/BKL051/work/"


def mean_variance(values, np):
    n = values.size
    total = int(values.sum(dtype=np.int64))
    square = int((values * values).sum(dtype=np.int64))
    return dict(pixels=n, sum=total, sumSquares=square, mean=total / n,
                sampleVariance=(n * square - total**2) / (n * (n - 1)))


def main(proposal_path, work, runtime, out):
    sys.path.insert(0, str(runtime))
    import numpy as np

    raw = proposal_path.read_bytes()
    if sha256(raw).hexdigest() != PROPOSAL_PIN:
        raise ValueError("Pinned proposal differs")
    plan = json.loads(raw)
    if plan["selectedGroupRef"] != "CAL-SERIES-04" or plan["executionAuthorized"] or plan["nativeAdmission"]:
        raise ValueError("Wrong scope")
    rows = plan["selectedRows"]
    if [row["inputRef"] for row in rows] != [f"CAL-{i:03d}" for i in range(10, 20)]:
        raise ValueError("Frozen cohort differs")

    def read(row):
        original = row["path"]
        if not original.startswith(NAMESPACE):
            raise ValueError("Unexpected input namespace")
        file = work.joinpath(*PureWindowsPath(original[len(NAMESPACE):]).parts)
        blob = file.read_bytes()
        if sha256(blob).hexdigest() != row["sha256"] or len(blob) != row["byteLength"]:
            raise ValueError("Pinned flat differs")
        magic, length, reserved = struct.unpack_from("<8sII", blob)
        limit = length + 16
        if magic != b"XISF0100" or reserved != 0 or limit != row["headerByteLength"]:
            raise ValueError("XISF header differs")
        if sha256(blob[:limit]).hexdigest() != row["headerSha256"]:
            raise ValueError("XISF header pin differs")
        image, = ET.fromstring(blob[16:limit]).findall(".//{*}Image")
        config = image.attrib
        where = f"attachment:{row['attachmentOffset']}:{row['attachmentByteLength']}"
        if (config["geometry"] != "2752:2160:1" or config["sampleFormat"] != "UInt16" or
                config["location"] != where or config.get("compression") or row["byteOrder"] != "little"):
            raise ValueError("Unsupported exact attachment layout")
        offset = row["attachmentOffset"]
        if offset + 11888640 != len(blob):
            raise ValueError("Unexpected attachment end")
        return np.frombuffer(blob, dtype="<u2", offset=offset).reshape(2160, 2752)

    y, x = np.ogrid[:2160, :2752]
    holdout = (y // 128 + x // 128) % 2 == 0
    regions = plan["producerPlan"]["predeclaredRegions"]
    comparisons = []
    for row_a, row_b in zip(rows[::2], rows[1::2], strict=True):
        a, b = read(row_a).astype(np.int64), read(row_b).astype(np.int64)
        raw_diff = b - a
        whole = mean_variance(raw_diff, np)
        if np.any(a == 0):
            raise ValueError("Scaling requires nonzero denominator in this exact cohort")
        ratio = b / a
        scale_from_a = float(np.median(ratio[holdout]))
        scale_from_b = float(np.median(ratio[~holdout]))
        residual = b - a * np.where(holdout, scale_from_b, scale_from_a)
        scaled_variance = float(np.var(residual, ddof=1))
        regional = []
        for region in regions:
            x0, y0 = region["x"], region["y"]
            index = np.s_[y0:y0+region["height"], x0:x0+region["width"]]
            exact = mean_variance(raw_diff[index], np)
            local_variance = float(np.var(residual[index], ddof=1))
            regional.append(dict(region=region["regionRef"], raw=exact, scaledVariance=local_variance,
                                 scaledMean=float(np.mean(residual[index]))))
        comparisons.append(dict(
            pair=[row_a["inputRef"], row_b["inputRef"]],
            raw=whole,
            illuminationRatios=[scale_from_a, scale_from_b],
            splitDifferencePp=100 * abs(scale_from_a-scale_from_b),
            crossfitScaledVariance=scaled_variance,
            scaledToRawVariance=scaled_variance / whole["sampleVariance"],
            clippingCounts=[dict(zero=int((frame == 0).sum()), maximum=int((frame == 65535).sum()))
                            for frame in (a, b)],
            regional=regional,
        ))
    result = dict(schema="BKL051_M51_LPRO_OFFLINE_FLAT_PAIRS_V1", proposalSha256=PROPOSAL_PIN,
                  analysis="Exact integer sums on raw differences; crossfit multiplicative scale across checkerboard tiles",
                  pairs=comparisons, darkBiasCorrected=False, physicalGainQualified=False, readNoiseQualified=False,
                  pairIndependenceQualified=False, nativeExecutions=0, scientificClosures=0)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
