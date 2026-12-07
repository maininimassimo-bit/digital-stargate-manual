"""Repeat paired exposure omissions on the frozen IC 1805 holdout."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

DRIVER_PIN = "c6d978bb1188c67cab5b251b1282ffd379a07181111e240129b1e8af789e01c9"
TEMPORAL_PIN = "951a588ea4107e4fab0801c64480b4397869b4e72420a87d87625da99377c321"
BASELINE_PIN = "92aa576b08abaedc83bd78f325078e2e40591cc6ec075b3add28c12f09558eb4"

def verified(path, expected):
    with path.open("rb") as stream:
        actual = file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"{path.name}: changed bytes")
    return path.read_text(encoding="utf-8-sig")

target, physical, packages, dll = map(Path, sys.argv[1:])
study = physical / "BKL046-CFA-IC1805-Debayer-Ordine-Reale-20261207"
driver = study / "debayer-ic1805.py"
previous = json.loads(verified(study / "riscontro.json", BASELINE_PIN))
driver_text = verified(driver, DRIVER_PIN)
temporal = physical / "BKL046-CFA-M8-M20-Debayer-Sensibilita-Temporale-20261207" / "sensibilita-temporale.py"
temporal_text = verified(temporal, TEMPORAL_PIN)
setup = driver_text[:driver_text.index("sums, counts =")]
exec(compile(setup, str(driver), "exec"), globals())

capture_report = json.loads(verified(capture / "riscontro.json", protocol["inputPins"]["capture"]))
frame_count = len(capture_report["inputs"]["lights"]) - 1
if frame_count != 38:
    raise ValueError("Unexpected exposure roster")
pair_count = frame_count // 2
cubes, included = {}, {}

def consume(state, j, shift, q, half, a, b, valid):
    key = state["ids"][j]
    if state["stellar"]["referenceTiles"][key][1] in protocol["fitTileRows"]:
        return
    origin = state["starts"][q]
    ordinal = state["i"]
    if np.any(origin % 2) or a.shape != (size, size) or half != ordinal % 2:
        raise ValueError("Unexpected crop phase, shape or exposure half")
    if not all(np.isfinite(data).all() for data in (a, b)):
        raise ValueError("Nonfinite calibrated data")
    if key not in cubes:
        cubes[key] = np.zeros((2, 3, 2, pair_count, 2, 2, N, N))
        included[key] = np.zeros((pair_count, 2), dtype=bool)
    pair = ordinal // 2
    if included[key][pair, half]:
        raise ValueError("Duplicate stellar exposure")
    included[key][pair, half] = True
    x0, y0 = origin - shift - state["ref"][j]
    taps = geometry(X + x0, Y + y0)
    for cal, data in enumerate((a, b)):
        for color, channel in enumerate(CHANNELS):
            for route, mode in enumerate(MODES):
                values, mask = sampled_native(data[None], valid, channel, mode)
                cubes[key][cal, color, route, pair, half] = deposit(values, mask, taps)

block = driver_text[driver_text.index("source_text ="):driver_text.index("def summarize(")]
block = block.replace('state = {"consume": consume}', 'state = {"consume": consume, "verify_counts": verify_counts}')
block = block.replace('if counts != expected or len(counts) != 32:',
                      'if verify_counts() != expected or len(expected) != 32:')
block = block.replace('len(counts)}', 'len(expected)}')

def verify_counts():
    return {key: flags.sum(axis=0).tolist() for key, flags in included.items()}

exec(compile(block, str(driver), "exec"), globals())
if verify_counts() != {r["ordinal"]: r["posesByHalf"] for r in previous["rows"]}:
    raise ValueError("Baseline pose associations differ")

common = temporal_text[temporal_text.index("def normalized("):temporal_text.index("\narchive =")]
common = common.replace("range(7)", "range(pair_count)").replace("reshape(2, 8, 2)", "reshape(2, pair_count + 1, 2)")
common = common.replace('    cells = [r[cal][channel]["pairSpecific"] for r in rows.values() if "pairSpecific" in r[cal][channel]]',
                        '    cells = [(r[cal][channel]["pairSpecific"], included[key].all(axis=1))\n'
                        '             for key, r in rows.items() if "pairSpecific" in r[cal][channel]]')
common = common.replace(
    '        selected = [x[slot]["flux"] for x in cells if x[slot]["state"] == "MEASURED"]',
    '        selected = [x[slot]["flux"] for x, eligible in cells if eligible[slot] and x[slot]["state"] == "MEASURED"]\n'
    '        if not selected:\n            outcomes.append({"stars": 0})\n            continue'
)
exec(compile(common, str(temporal), "exec"), globals())

def historic(row):
    adjusted = {cal: {} for cal in "AB"}
    for cal, channels in row.items():
        for channel, cell in channels.items():
            adjusted[cal][channel] = cell.copy()
            if "modes" in cell:
                adjusted[cal][channel]["modes"] = {
                    mode: [{"measuredFlux": f} for f in measurement["fluxByHalf"]]
                    for mode, measurement in cell["modes"].items()
                }
    return adjusted

rows = {r["ordinal"]: analyze(cubes[r["ordinal"]], historic(r["results"])) for r in previous["rows"]}
report = {
    "schema": "BKL046_IC1805_CFA_PAIRED_EXPOSURE_SENSITIVITY_V1",
    "pins": {**previous["pins"], "ic1805Driver": DRIVER_PIN, "temporalImplementation": TEMPORAL_PIN,
             "baseline": BASELINE_PIN},
    "exposureOrder": [row["member"] for row in state["reg"]["rows"]],
    "scenarios": [None, *[[i, i+1] for i in range(1, frame_count, 2)]],
    "commonSupportAcrossBothRoutesHalvesAndAllScenarios": True,
    "pairSpecificRequiresStarObservedInBothOmittedExposures": True,
    "fluxArrayAxes": ["route", "scenario", "half"], "routeOrder": list(MODES), "rows": rows,
    "starExposurePresenceByPair": {key: flags.tolist() for key, flags in included.items()},
    "summary": {cal: {ch: summarize(rows, cal, ch) for ch in CHANNELS} for cal in "AB"},
    "summaryPairSpecificSupport": {cal: {ch: pair_summary(rows, cal, ch) for ch in CHANNELS} for cal in "AB"},
    "nativeExecutions": 0, "scientificClosures": 0,
}
encoded = json.dumps(report, indent=2, allow_nan=False) + "\n"
with target.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(encoded)
