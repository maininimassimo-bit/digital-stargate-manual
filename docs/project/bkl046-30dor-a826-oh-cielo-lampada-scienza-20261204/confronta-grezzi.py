"""Compare the fixed OH index on the same detector samples in six MUSE originals."""
from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

root, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
from astropy.io import fits

sky_dir = root / "BKL046-30Dor-A826-grezzi-cielo-illuminazione-20261204"
science_dir = root / "BKL046-30Dor-A826-grezzi-IFU24-20261204"
pins = {
    "geometryCode": "b5c7bc991756e589bdbef91a9b4e5a03319e0a2f185275ea8479e088bae7b9c1",
    "skyInventory": "c0516e15839163121aa446c241979212b0379fa6178073bac8bb30b95ed10fbf",
    "scienceInventory": "3c2f34e1c4465b6d75f3b1ebde34932946fffc910320ba882c8488ee72b19406",
}
def pinned(path, pin):
    data = path.read_bytes()
    if sha256(data).hexdigest() != pin:
        raise ValueError(f"Different content: {path.name}")
    return data

source = pinned(sky_dir / "misura-oh-grezzo.py", pins["geometryCode"]).decode()
entry, separator, _ = source.partition("\nresults=[]")
if not separator:
    raise ValueError("Pinned entry missing")
replacements = {
    "root, work, runtime, output=map(Path,sys.argv[1:])": "root, work, runtime, output=paths",
    "def extract_table(table, sibling, img):": "def extract_table(table, sibling):",
}
for start, end in replacements.items():
    if entry.count(start) != 1:
        raise ValueError("Pinned geometry entry changed")
    entry = entry.replace(start, end)
entry, separator, _ = entry.partition("    counts=img[y-1,x-1].astype(float)")
if not separator:
    raise ValueError("Pinned detector extraction changed")
entry += "    return x-1,y-1,wavelengths\n"
context = {"paths": (root, sky_dir, runtime, output)}
exec(compile(entry, str(sky_dir / "misura-oh-grezzo.py"), "exec"), context)

sky_files = json.loads(pinned(sky_dir / "riscontro.json", pins["skyInventory"]))["records"]
science_files = json.loads(pinned(science_dir / "acquisizione.json", pins["scienceInventory"]))["detectorFiles"]
sky, = (r for r in sky_files if r["role"] == "SKY")
lamp, = (r for r in sky_files if r["role"] == "ILLUM")
originals = {"sky": (sky_dir / sky["file"], sky["sha256"]),
             "lamp": (sky_dir / lamp["file"], lamp["sha256"])}
for n, row in enumerate(science_files, 1):
    originals[f"science{n}"] = (science_dir / row["name"], row["sha256"])
if len(originals) != 6:
    raise ValueError("Unexpected exposure census")
for name, (path, pin) in originals.items():
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != pin:
            raise ValueError(f"Raw archive input changed: {name}")

center = context["pair_center"]
offsets = (0, -8, -4, 4, 8)
def summarise(values):
    return {"n": len(values), "q10": float(np.quantile(values, .1)),
            "median": float(np.median(values)), "q90": float(np.quantile(values, .9)),
            "positive": int(np.count_nonzero(values > 0))}

def measure(masks, signals):
    result = {}
    for shift, (core, blue, red) in masks.items():
        support = [int(np.count_nonzero(m)) for m in (core, blue, red)]
        if min(support) < 8:
            continue
        quants = np.stack([np.quantile(signals[:, m], [.25, .5], axis=1)
                           for m in (core, blue, red)])
        result[str(shift)] = {
            "supportSamePixels": support,
            "perExposureQuantileIndexAdu": (quants[0] - .5 * (quants[1] + quants[2])).T.tolist(),
        }
    return result

channels = []
with ExitStack() as stack:
    opened = {name: stack.enter_context(fits.open(path, memmap=True))
              for name, (path, _) in originals.items()}
    trace = stack.enter_context(fits.open(context["sources"]["TRACE_TABLE"], memmap=False))
    wave = stack.enter_context(fits.open(context["sources"]["WAVECAL_TABLE"], memmap=False))
    exptime = {name: float(handle[0].header["EXPTIME"]) for name, handle in opened.items()}
    if not all(t > 0 for t in exptime.values()) or exptime["sky"] != 300.:
        raise ValueError("Exposure metadata differs")
    for ifu in range(1, 25):
        channel = f"CHAN{ifu:02}"
        traces = {int(row["SliceNo"]): row for row in trace[channel].data}
        waves = {int(row["SliceNo"]): row for row in wave[channel].data}
        if set(traces) != set(range(1, 49)) or set(waves) != set(traces):
            raise ValueError(f"Incomplete calibrated slice set: {channel}")
        images = [context["trim"](handle[channel]) for handle in opened.values()]
        bins = []
        for i in range(1, 49):
            x, y, wavelengths = context["extract_table"](traces[i], waves[i])
            signals = np.stack([img[y, x] for img in images])
            common = np.isfinite(wavelengths) & np.all((signals > 0) & (signals <= 65500), axis=0)
            distances = wavelengths[common] - center
            masks = {}
            for shift in offsets:
                d = distances - shift
                masks[shift] = (abs(d) <= .625, (d >= -2.5) & (d <= -1.25), (d >= 1.25) & (d <= 2.5))
            bins.append({"slice": i, "comparisons": measure(masks, signals[:, common])})
        channels.append({"ifu": channel, "slices": bins})
        del images
        print(channel, file=sys.stderr, flush=True)

aggregate = {}
by_channel = {}
for offset in offsets:
    key = str(offset)
    matrix = []
    summaries = []
    for channel in channels:
        samples = [r["comparisons"][key]["perExposureQuantileIndexAdu"] for r in channel["slices"]
                   if key in r["comparisons"]]
        values = np.asarray(samples)
        if not len(values):
            continue
        matrix.extend(samples)
        summaries.append({"channel": channel["ifu"], "slices": len(values),
                          "medianRawIndexAdu": np.median(values, axis=0).tolist()})
    by_channel[key] = summaries
    values = np.asarray(matrix)
    if not len(values):
        raise ValueError(f"No common support: {offset}")
    entry = {}
    for i, name in enumerate(originals):
        entry[name] = {q: summarise(values[:, i, j]) for j, q in enumerate(("q25", "q50"))}
        if name.startswith("science"):
            for j, q in enumerate(("q25", "q50")):
                delta = values[:, i, j] / exptime[name] - values[:, 0, j] / exptime["sky"]
                entry[name][q]["pairedRawRateDifferenceAduPerSecond"] = summarise(delta)
    aggregate[key] = entry

report = {
    "schema": "BKL046_30DOR_A826_MATCHED_RAW_OH_SKY_LAMP_SCIENCE_V1",
    "pins": pins, "fixedCenterAirAngstrom": center, "fixedOffsetAngstrom": offsets,
    "inputExposures": [{"label": key, "file": path.name, "sha256": pin, "seconds": exptime[key]}
                       for key, (path, pin) in originals.items()],
    "measure": "per-exposure raw detector quantile within common core and sideband samples",
    "aggregate": aggregate, "byChannel": by_channel, "channels": channels,
    "scienceMinusSkyRateIsRawDetectorComparison": True,
    "historicalSkyModelRecovered": False, "fluxCalibrationApplied": False,
    "scientificClosures": 0, "nativeExecutions": 0,
}
with output.open("x", encoding="utf-8", newline="\n") as f:
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=f)
