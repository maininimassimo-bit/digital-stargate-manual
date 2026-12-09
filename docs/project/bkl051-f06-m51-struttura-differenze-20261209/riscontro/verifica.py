"""Diagnose spatial structure in the frozen five F06 flat differences."""
from hashlib import sha256
from itertools import combinations
import json
from math import sqrt
from pathlib import Path
import runpy
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
ORACLE = ROOT / "BKL051-F06-M51-Oracolo-Intero-20261209"
ORACLE_SOURCE = "822fbeca447c362a2ddb456aaddf03eca39108711d8ff7ba3fc2ec6d626d3873"
ORACLE_RECORD = "bb0cdf2155e0965fa83c8fe8c36f7fda0c2fbe487d2b24a13a956cf8137d650d"


def correlation(left, right):
    if left.shape != right.shape:
        raise ValueError("Coordinate pairing differs")
    left_sum = int(left.sum(dtype=np.int64))
    right_sum = int(right.sum(dtype=np.int64))
    n = left.size
    cross = int(np.multiply(left, right, dtype=np.int64).sum(dtype=np.int64))
    ll = int(np.square(left, dtype=np.int64).sum(dtype=np.int64))
    rr = int(np.square(right, dtype=np.int64).sum(dtype=np.int64))
    variance = (n * ll - left_sum**2) * (n * rr - right_sum**2)
    if variance <= 0:
        raise ValueError("Correlation undefined")
    return (n * cross - left_sum * right_sum) / sqrt(variance)


def block_ratio(frame, size):
    h, w = (dimension // size for dimension in frame.shape)
    array = frame[:h * size, :w * size]
    blocks = array.reshape(h, size, w, size).mean(axis=(1, 3))
    return {"pixelsInBlock": size**2, "blocks": blocks.size, "trimmedPixels": frame.size - array.size,
            "ratio": float(blocks.var(ddof=1) * size**2 / array.var(ddof=1))}


def summarize(frame):
    variance = frame.var()
    return {"rowMeanVarianceFraction": float(frame.mean(axis=1).var() / variance),
            "columnMeanVarianceFraction": float(frame.mean(axis=0).var() / variance),
            "lags": [{"pixels": lag, "axisX": correlation(frame[:, :-lag], frame[:, lag:]),
                      "axisY": correlation(frame[:-lag, :], frame[lag:, :])} for lag in (1, 2, 4, 8)],
            "blockMeanVariance": [block_ratio(frame, size) for size in (8, 16)]}


def main(root):
    if sha256((ORACLE / "verifica.py").read_bytes()).hexdigest() != ORACLE_SOURCE:
        raise ValueError("Independent decoder differs")
    ref = runpy.run_path(str(ORACLE / "verifica.py"))
    previous = json.loads(ref["pinned"](ORACLE / "riscontro.json", ORACLE_RECORD))
    design, custody, envelope = (json.loads(ref["pinned"](root / "material" / name, previous["sourcePins"][name]))
        for name in ("calibration-pair-design.json", "custody.json", "calibration-envelope.json"))
    cohort, = [row for row in design["groups"] if row["groupRef"] == "CAL-SERIES-04"]
    copies = {row["inputRef"]: row for row in custody["copies"]}
    headers = {row["inputRef"]: row["envelope"] for row in envelope["rows"]}
    ids = [name for pair in cohort["pairs"] for name in pair["inputRefs"]]
    if len(set(ids)) != 10 or len(ids) != 10 or set(ids) != set(copies) or len(previous["pairs"]) != 5:
        raise ValueError("Frozen cohort differs")
    differences = []
    summaries = []
    for pair, oracle in zip(cohort["pairs"], previous["pairs"], strict=True):
        if (pair["pairRef"], pair["inputRefs"]) != (oracle["pairRef"], oracle["inputRefs"]):
            raise ValueError("Frozen pair order differs")
        sources = []
        for name, pin in zip(pair["inputRefs"], pair["sourceSha256"], strict=True):
            record = copies[name]
            path = Path(record["path"])
            if path.parent != root / "inputs" or record["sha256"] != pin:
                raise ValueError("Frozen path or hash differs")
            sources.append(ref["decode"](ref["pinned"](path, pin), headers[name]))
        diff = np.subtract(*sources, dtype=np.int32)
        old = oracle["regions"][0]["difference"]
        if (diff.size != 5944320 or int(diff.sum(dtype=np.int64)) != old["sumAdu"]
                or int(np.square(diff, dtype=np.int64).sum(dtype=np.int64)) != old["sumSquaresAdu2"]):
            raise ValueError("Full-frame oracle differs")
        differences.append(diff)
        summaries.append({"pairRef": pair["pairRef"], **summarize(diff)})
    cross = [{"pairRefs": [summaries[i]["pairRef"], summaries[j]["pairRef"]],
              "sameCoordinateCorrelation": correlation(differences[i], differences[j])}
             for i, j in combinations(range(len(differences)), 2)]
    return {"schema": "BKL051_F06_SPATIAL_DIFFERENCE_STRUCTURE_V1", "allIntegerMomentsReproduced": True,
            "files": len(ids), "pairs": summaries, "crossPairs": cross, "oracleReceiptSha256": ORACLE_RECORD,
            "nativeExecutions": 0, "admissionRequested": False, "scientificAcceptance": False}


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, allow_nan=False))