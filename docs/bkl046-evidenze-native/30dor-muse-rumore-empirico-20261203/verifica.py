"""Measure empirical continuum residuals on the six fixed 30 Dor A patches."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

runtime, cube_dir, protocol_file, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
from astropy.io import fits

protocol_bytes = protocol_file.read_bytes()
p = json.loads(protocol_bytes)

def load_pinned(name, key):
    raw = (cube_dir / name).read_bytes()
    assert sha256(raw).hexdigest() == p[key]
    return json.loads(raw)

manifest = load_pinned("ingressi.json", "inputManifestSha256")
prior = load_pinned("riscontro.json", "priorReportSha256")
cube = cube_dir / manifest["name"]
assert cube.stat().st_size == manifest["bytes"]
with cube.open("rb") as stream:
    assert file_digest(stream, "sha256").hexdigest() == manifest["sha256"]

def measure(wave, values, variances, adjacent):
    sigma = np.sqrt(variances)
    x = wave - wave.mean()
    design = np.column_stack((np.ones_like(x), x))
    params, _, rank, _ = np.linalg.lstsq(design / sigma[:, None], values / sigma, rcond=None)
    assert rank == 2
    z = (values - design @ params) / sigma
    return dict(rms=float(np.linalg.norm(z) / np.sqrt(len(z)-2)),
                mad=float(1.4826 * np.median(np.abs(z - np.median(z)))),
                adjacentPairs=int(np.sum(adjacent)),
                lag1=float(np.corrcoef(z[:-1][adjacent], z[1:][adjacent])[0, 1])
                if np.sum(adjacent) >= 3 else None)

rows = []
with fits.open(cube, memmap=True, lazy_load_hdus=False) as hdus:
    data, stat = hdus["DATA"], hdus["STAT"]
    assert data.shape == stat.shape
    h = data.header
    keys = ("CRVAL3", "CRPIX3", "CD3_3", "CTYPE3", "CUNIT3")
    assert all(h[key] == stat.header[key] for key in keys)
    assert (h["CTYPE3"], h["CUNIT3"]) == ("AWAV", "Angstrom")
    wave = h["CRVAL3"] + (np.arange(data.shape[0])+1-h["CRPIX3"]) * h["CD3_3"]
    half = p["apertureWidth"] // 2
    assert 2 * half + 1 == p["apertureWidth"]
    assert len(prior["rows"]) == 6
    for old in prior["rows"]:
        x, y = old["musePixel"]
        for left, right in p["airWindowsAngstrom"]:
            selected = np.flatnonzero((wave >= left) & (wave <= right))
            assert np.all(np.diff(selected) == 1)
            window = slice(selected[0], selected[-1] + 1)
            cut = (window, slice(y-half, y+half+1), slice(x-half, x+half+1))
            signal = np.asarray(data.data[cut], dtype=np.float64)
            variance = np.asarray(stat.data[cut], dtype=np.float64)
            valid = np.all(np.isfinite(signal) & np.isfinite(variance) & (variance > 0),
                           axis=(1, 2))
            row = dict(pixel=[x, y], window=[left, right], channels=int(np.sum(valid)))
            rows.append(row)
            if row["channels"] < p["minChannels"]:
                row["state"] = "INSUFFICIENT_CHANNELS"
                continue
            w = wave[window][valid]
            adjacent = np.diff(selected[valid]) == 1
            shape = (len(w), p["apertureWidth"] ** 2)
            v, s = variance[valid].reshape(shape), signal[valid].reshape(shape)
            summed = measure(w, s.sum(axis=1), v.sum(axis=1), adjacent)
            singles = [measure(w, s[:, k], v[:, k], adjacent) for k in range(s.shape[1])]
            med = {key: float(np.median([value[key] for value in singles])) for key in ("rms", "mad")}
            row.update(state="EVALUATED", sum=summed, spaxels=singles,
                       spaxelMedian=med, sumToSpaxelMedianRms=summed["rms"] / med["rms"])

with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(protocolSha256=sha256(protocol_bytes).hexdigest(), inputSha256=manifest["sha256"],
                   rows=rows, noiseModelQualified=False, nativeExecutions=0),
              stream, sort_keys=True, indent=2, allow_nan=False)
    stream.write("\n")
