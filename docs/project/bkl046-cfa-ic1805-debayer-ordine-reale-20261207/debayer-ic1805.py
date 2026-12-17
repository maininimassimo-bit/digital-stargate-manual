"""Repeat the M8-M20 CFA experiment on the frozen IC 1805 holdout."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

ENGINE_PIN = "b5c440a116b84fac9acaa294ba7bcd6eb250957ff5a032954e03ad29c0351814"
PROTOCOL_PIN = "5a7a70de8961877c3822ceb55666608fa68223f0a9209638e05d57547dc6024c"
METHOD_PIN = "b189d01f7502656a54b179d760d0d66d8c47f2f0835bf796d32d892db7602aa6"

def verified_text(path, expected):
    with path.open("rb") as stream:
        actual = file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"{path}: SHA-256 mismatch ({actual})")
    return path.read_text(encoding="utf-8-sig")

out, physical, packages, dll = map(Path, sys.argv[1:])
root = physical / "BKL046-CFA-IC1805-risoluzione-v1"
engine = root / "match_heart_radius.py"
protocol = json.loads(verified_text(root / "protocollo.json", PROTOCOL_PIN))
capture = physical / "BKL046-CFA-IC1805-v1"
method = physical / "BKL046-CFA-M8-M20-Debayer-Ordine-Reale-20261207" / "debayer-reale.py"
method_text = verified_text(method, METHOD_PIN)
size = 2 * protocol["inputRadius"]
sys.path.insert(0, str(packages))
import numpy as np

start = method_text.index("SIZE=48")
end = method_text.index("def read_stamp")
local = method_text[start:end].replace("SIZE=48", f"SIZE={size}", 1)
exec(compile(local, str(method), "exec"), globals())
sums, counts = {}, {}

def consume(state, j, shift, q, half, a, b, valid):
    key = state["ids"][j]
    if state["stellar"]["referenceTiles"][key][1] in protocol["fitTileRows"]:
        return
    origin = state["starts"][q]
    if np.any(origin % 2) or a.shape != (size, size):
        raise ValueError("Unexpected crop phase or shape")
    for data in (a, b):
        if not np.all(np.isfinite(data)):
            raise ValueError("Nonfinite calibrated data")
    center = origin - shift - state["ref"][j]
    x, y = X + center[0], Y + center[1]
    taps = geometry(x, y)
    injected = [source(x, y, width) for width in MODEL_WIDTH]
    counts.setdefault(key, [0, 0])[half] += 1
    for calibration, data in zip("AB", (a, b), strict=True):
        planes = np.stack([data, *injected])
        for channel in CHANNELS:
            for mode in MODES:
                label = (key, calibration, channel, half, mode)
                if label not in sums:
                    sums[label] = np.zeros((4, N, N))
                values, mask = sampled_native(planes, valid, channel, mode)
                sums[label] += deposit(values, mask, taps)

source_text = verified_text(engine, ENGINE_PIN)
boundary = "        for k,(j,shift,q) in enumerate(group):"
if source_text.count(boundary) != 1:
    raise ValueError("Calibration loop changed")
prefix = source_text.split(boundary)[0]
prefix += boundary + "\n            consume(globals(),j,shift,q,half,aa[k],bb[k],valid[k])\n"
args = [root, capture, physical / "BKL046-CFA-IC1805-stelle-v1",
        physical / "BKL046-CFA-IC1805-verdi-v1",
        physical / "BKL046-CFA-IC1805-copertura-v1",
        physical / "BKL046-CFA-M8-M20-interpolazione-v1" / "compare.py",
        capture / "rawpy-wheel", dll, packages, out]
state = {"consume": consume}
saved = sys.argv
try:
    sys.argv = [str(engine), *map(str, args)]
    exec(compile(prefix, str(engine), "exec"), state)
finally:
    sys.argv = saved

expected = {key: state["row_by_id"][key]["matchedPerHalf"] for key in state["ids"]
            if state["stellar"]["referenceTiles"][key][1] not in protocol["fitTileRows"]}
if counts != expected or len(counts) != 32:
    raise ValueError(f"Unexpected holdout or pose counts: {len(counts)}")

def summarize(rows, cal, ch, mode):
    selected = [r["results"][cal][ch]["modes"][mode] for r in rows
                if r["results"][cal][ch]["state"] == "MEASURED"]
    if not selected:
        return {"stars": 0}
    flux = np.array([v["fluxByHalf"] for v in selected])
    repeatability = 200 * np.abs(flux[:, 0] - flux[:, 1]) / flux.sum(axis=1)
    return {"stars": len(selected), "p90HalfFluxDifferencePercent": float(np.percentile(repeatability, 90)),
            "injectionMedianPercent": {kind: float(100*np.median(
                [r["injectionRecoveryByHalf"][kind] for r in selected])) for kind in MODELED}}

rows = []
for key in sorted(counts):
    results = {cal: {} for cal in "AB"}
    for cal in results:
        for ch in CHANNELS:
            packed = {(half, mode): sums[key, cal, ch, half, mode]
                      for half in (0, 1) for mode in MODES}
            common = np.logical_and.reduce([stack[0] > 1e-8 for stack in packed.values()])
            ideal = measure(np.stack([source(GX, GY, width) for width in MODEL_WIDTH]), common)
            if ideal is None:
                results[cal][ch] = {"state": "INSUFFICIENT_SHARED_APERTURE"}
                continue
            modes = {}
            for mode in MODES:
                measured = []
                for half in (0, 1):
                    planes = packed[half, mode]
                    covered = planes[:1] > 1e-8
                    output = np.divide(planes[1:], planes[:1], out=np.zeros_like(planes[1:]), where=covered)
                    measured.append(measure(output, common))
                matrix = np.asarray(measured)
                modes[mode] = {"fluxByHalf": matrix[:, 0].tolist(),
                               "injectionRecoveryByHalf": {kind: (matrix[:, j+1] / ideal[j]).tolist()
                                                           for j, kind in enumerate(MODELED)}}
            positive = all(min(v["fluxByHalf"]) > 0 for v in modes.values())
            results[cal][ch] = {"state": "MEASURED" if positive else "NONPOSITIVE_FLUX",
                                "commonPixels": int(common.sum()), "modes": modes}
    rows.append({"ordinal": key, "posesByHalf": counts[key], "results": results})
report = {"schema": "BKL046_IC1805_REAL_RGGB_DEBAYER_ORDER_V1",
          "pins": {"calibrationEngine": ENGINE_PIN, "protocol": PROTOCOL_PIN, "comparison": METHOD_PIN,
                   "rawArchive": protocol["archive"], **protocol["inputPins"]},
          "method": {"drop": DROP, "pixelScale": DX, "apertureRadius": 6, "backgroundAnnulus": [9, 12],
                     "minimumSharedApertureAndRing": .95, "injectionSigma": dict(zip(MODELED, MODEL_WIDTH))},
          "rows": rows,
          "summary": {cal: {ch: {mode: summarize(rows, cal, ch, mode) for mode in MODES}
                            for ch in CHANNELS} for cal in "AB"},
          "pixInsightStarted": False, "admissionRequested": False}
with out.open("x", encoding="utf-8", newline="\n") as stream:
    stream.write(json.dumps(report, indent=2, allow_nan=False) + "\n")
print(json.dumps(report["summary"]))
