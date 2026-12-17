"""Measure recurrent difference outliers without changing F06 input or acceptance rules."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys

import numpy as np


ROOT = Path(__file__).resolve().parent
ORACLE = ROOT.parent / "BKL051-F06-M51-Oracolo-Intero-20261209"
ORACLE_SOURCE = "822fbeca447c362a2ddb456aaddf03eca39108711d8ff7ba3fc2ec6d626d3873"
ORACLE_RECORD = "bb0cdf2155e0965fa83c8fe8c36f7fda0c2fbe487d2b24a13a956cf8137d650d"
PROTOCOL = "70b8e33f619312a65bf2781a8077e04491ed9b9cb32f65d1a7fb61d60e911110"
THRESHOLDS = (4, 6, 8)


def sources(root):
    oracle_path = ORACLE / "verifica.py"
    if sha256(oracle_path.read_bytes()).hexdigest() != ORACLE_SOURCE:
        raise ValueError("Pinned decoder differs")
    oracle = runpy.run_path(str(oracle_path))
    pinned, decode = (oracle[name] for name in ("pinned", "decode"))
    previous = json.loads(pinned(ORACLE / "riscontro.json", ORACLE_RECORD))
    design, custody, envelope = (json.loads(pinned(root / "material" / name, previous["sourcePins"][name]))
                                 for name in ("calibration-pair-design.json", "custody.json", "calibration-envelope.json"))
    cohort, = [row for row in design["groups"] if row["groupRef"] == "CAL-SERIES-04"]
    copies = {row["inputRef"]: row for row in custody["copies"]}
    headers = {row["inputRef"]: row["envelope"] for row in envelope["rows"]}
    ids = [name for pair in cohort["pairs"] for name in pair["inputRefs"]]
    if len(ids) != 10 or len(set(ids)) != 10 or set(ids) != set(copies) or len(previous["pairs"]) != 5:
        raise ValueError("Frozen cohort differs")
    frames, cap, pairs = [], [], []
    for pair, reference in zip(cohort["pairs"], previous["pairs"], strict=True):
        if (pair["pairRef"], pair["inputRefs"]) != (reference["pairRef"], reference["inputRefs"]):
            raise ValueError("Frozen pairing differs")
        images = []
        for name, pin in zip(pair["inputRefs"], pair["sourceSha256"], strict=True):
            copy = copies[name]
            location = Path(copy["path"])
            if location.parent != root / "inputs" or copy["sha256"] != pin:
                raise ValueError("Input custody differs")
            image = decode(pinned(location, pin), headers[name])
            cap.append({"inputRef": name, "zero": int((image == 0).sum()), "maxUInt16": int((image == 65535).sum())})
            images.append(image)
        delta = np.subtract(*images, dtype=np.int32)
        expected = reference["regions"][0]["difference"]
        if (delta.size != 5944320 or int(delta.sum(dtype=np.int64)) != expected["sumAdu"]
                or int(np.square(delta, dtype=np.int64).sum(dtype=np.int64)) != expected["sumSquaresAdu2"]):
            raise ValueError("Full-frame integer reference differs")
        frames.append(delta)
        pairs.append(pair["pairRef"])
    return np.stack(frames), cap, pairs


def independent_expected(flags):
    p = flags.mean(axis=(1, 2))
    zero, one, multiple = 1.0, 0.0, 0.0
    for chance in p:
        multiple += one*chance
        zero, one = zero*(1-chance), one*(1-chance)+zero*chance
    return float(multiple)*flags.shape[1]*flags.shape[2]


def summarize(diffs, pair_refs):
    heights = np.linspace(0, diffs.shape[1], 11, dtype=int)
    widths = np.linspace(0, diffs.shape[2], 13, dtype=int)
    mask6 = np.zeros_like(diffs, dtype=bool)
    tail_counts = np.zeros((len(THRESHOLDS), len(diffs)), dtype=np.int64)
    recurrent = np.zeros(len(THRESHOLDS), dtype=np.int64)
    signed = np.zeros_like(recurrent)
    null_expected = np.zeros(len(THRESHOLDS))
    scales = []
    for y, x in product(range(10), range(12)):
        sy, sx = slice(heights[y], heights[y+1]), slice(widths[x], widths[x+1])
        block = diffs[:, sy, sx]
        center = np.median(block, axis=(1, 2))[:, None, None]
        residual = block-center
        scale = np.median(np.abs(residual), axis=(1, 2))*1.4826022185
        if (scale <= 0).any():
            raise ValueError("Undefined robust scale")
        scales.append(scale)
        z = residual/scale[:, None, None]
        for i, t in enumerate(THRESHOLDS):
            positive, negative = z > t, z < -t
            flags = positive | negative
            tail_counts[i] += flags.sum(axis=(1, 2))
            recurrent[i] += ((flags.sum(axis=0)) >= 2).sum()
            signed[i] += ((positive.sum(axis=0) >= 2) | (negative.sum(axis=0) >= 2)).sum()
            null_expected[i] += independent_expected(flags)
            if t == 6:
                mask6[:, sy, sx] = flags
    scale_array = np.asarray(scales)
    return {
        "thresholds": {str(t): {"countsByPair": counts.tolist(), "samePixelAtLeastTwoPairs": int(n),
                                "sameSignAtLeastTwoPairs": int(s), "independentMarginalReference": float(e)}
                       for t, counts, n, s, e in zip(THRESHOLDS, tail_counts, recurrent, signed, null_expected, strict=True)},
        "sixScaleVarianceSensitivity": [
            {"pairRef": name, "scaleAduMinMax": [float(scale_array[:, i].min()), float(scale_array[:, i].max())],
             "trimmedToFullVarianceRatio": float(row[~outliers].var()/row.var())}
            for i, (name, row, outliers) in enumerate(
                zip(pair_refs, diffs, mask6, strict=True))],
    }


def main(output, folder):
    if sha256((ROOT / "PROTOCOLLO.md").read_bytes()).hexdigest() != PROTOCOL:
        raise ValueError("Pinned protocol differs")
    diffs, saturation, pairs = sources(folder)
    result = summarize(diffs, pairs) | {
        "group": "CAL-SERIES-04", "pairOrder": pairs, "sensorCodeEndpoints": saturation,
        "pixelsPerPair": diffs[0].size, "cellsPerPair": 120, "protocolSha256": PROTOCOL,
        "oracleReceiptSha256": ORACLE_RECORD, "scientificAcceptance": False, "nativeExecutions": 0,
    }
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
