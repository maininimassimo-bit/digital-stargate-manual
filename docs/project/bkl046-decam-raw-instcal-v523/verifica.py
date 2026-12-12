import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(path, expected):
    with path.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != expected:
            raise ValueError(f"Pin FITS difforme: {path.name}")


def section(s):
    m = re.fullmatch(r"\[(\d+):(\d+),(\d+):(\d+)\]", s)
    if m is None:
        raise ValueError("Sezione FITS difforme")
    x0, x1, y0, y1 = map(int, m.groups())
    return slice(y0 - 1, y1), slice(x0 - 1, x1)


def raw_active(path):
    with fits.open(path, memmap=False) as image:
        a = image["S12"]
        head, h = image[0].header.copy(), a.header.copy()
        p = a.data.astype(np.float32)
    halves = []
    for amp in "BA":
        bias = p[section(h[f"BIASSEC{amp}"])]
        active = p[section(h[f"DATASEC{amp}"])]
        halves.append(active - np.median(bias, axis=1, keepdims=True))
    data = np.concatenate(halves, axis=1)
    if data.shape != (4096, 2048) or h["CCDNUM"] != 23:
        raise ValueError("Geometria raw difforme")
    return head, h, data


def lap(data):
    core = data[1:-1, 1:-1]
    hp = 4 * core - data[:-2, 1:-1] - data[2:, 1:-1] - data[1:-1, :-2] - data[1:-1, 2:]
    return np.pad(hp, 1, constant_values=np.nan)


def normalize(sample):
    lo, hi = np.quantile(sample, [.01, .99])
    value = np.clip(sample.astype(np.float64), lo, hi)
    value -= value.mean()
    scale = np.linalg.norm(value)
    if not scale:
        raise ValueError("Contrasto nullo")
    return value / scale


plan_bytes = (here / "protocollo.json").read_bytes()
settings = json.loads(plan_bytes)
raw_receipt = (here / "acquisizione.json").read_bytes()
if len(sys.argv) != 2 or sha(raw_receipt) != sys.argv[1]:
    raise ValueError("Ricevuta raw difforme")
instcal_base = here.parent / "BKL046-DECam-bordi-holdout-FITS-v519"
receipt = (instcal_base / "acquisizione.json").read_bytes()
if sha(receipt) != settings["instcalReceiptSha256"]:
    raise ValueError("Ricevuta InstCal difforme")
visits = json.loads(receipt)["visits"]
results = []
for r in json.loads(raw_receipt)["records"]:
    if r["eligibleArchiveEntries"] != 1:
        results.append({"visit": r["visit"], "proposal": r["proposal"], "status": "RAW_UNAVAILABLE"})
        continue
    path = here / r["file"]
    verify(path, r["sha256"])
    rh, raw_geom, active = raw_active(path)
    sci, dq = (visits[r["visit"]][part] for part in ("sci", "dq"))
    sci_path, dq_path = (instcal_base / part["file"] for part in (sci, dq))
    verify(sci_path, sci["sha256"])
    verify(dq_path, dq["sha256"])
    with fits.open(sci_path, memmap=False) as image, fits.open(dq_path, memmap=False) as mask:
        science = image["S12"].data.astype(np.float32)
        quality = mask["S12"].data
        sh, geom = image[0].header, image["S12"].header
        identity = ("DATE-OBS", "EXPNUM", "EXPTIME", "OBSID", "FILTER")
        if any(rh[k] != sh[k] for k in identity) or geom["CCDNUM"] != 23:
            raise ValueError(f"Raw e InstCal di esposizioni diverse: {r['visit']}")
        science_det = geom["DETSEC"]
    height, width = science.shape
    if science.shape != (4094, 2046) or quality.shape != science.shape:
        raise ValueError("Geometria InstCal difforme")
    s_lap, raw_lap = lap(science), lap(active)
    quadrants = []
    full = []
    margin = 96
    for yy, xx in itertools.product(range(2), repeat=2):
        ys, xs = np.meshgrid(np.arange(yy * (height // 2) + margin, (yy + 1) * (height // 2) - margin, 3),
                             np.arange(xx * (width // 2) + margin, (xx + 1) * (width // 2) - margin, 3),
                             indexing="ij")
        ys, xs = ys.ravel(), xs.ravel()
        valid = np.isfinite(s_lap[ys, xs])
        for dy, dx in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            valid &= quality[ys + dy, xs + dx] == 0
        ys, xs = ys[valid], xs[valid]
        features = s_lap[ys, xs]
        strong = np.abs(features) >= np.quantile(np.abs(features), .90)
        if int(strong.sum()) < 2000:
            raise ValueError("Supporto insufficiente nel quadrante")
        ys, xs, profile = ys[strong], xs[strong], normalize(features[strong])
        candidates = []
        for fy, fx in itertools.product((False, True), repeat=2):
            oriented = raw_lap[::-1 if fy else 1, ::-1 if fx else 1]
            for dy, dx in itertools.product(range(3), repeat=2):
                score = float(profile @ normalize(oriented[ys + dy, xs + dx]))
                candidates.append({"dy": dy, "dx": dx, "flipY": fy, "flipX": fx, "score": score})
        candidates.sort(key=lambda c: -c["score"])
        best, second = candidates[:2]
        shifted = raw_lap[::-1 if best["flipY"] else 1, ::-1 if best["flipX"] else 1]
        null = float(profile @ normalize(shifted[ys + best["dy"] + 32, xs + best["dx"] + 32]))
        passed = best["score"] >= .35 and best["score"] - max(second["score"], null) >= .10
        full.append({key: best[key] for key in ("dx", "dy", "flipX", "flipY")})
        quadrants.append({"yHalf": yy, "xHalf": xx, "points": len(ys), "winner": best, "runnerUp": second,
                          "displacedScore": null, "passes": passed})
    agree = all(q["passes"] for q in quadrants) and all(f == full[0] for f in full)
    results.append({"visit": r["visit"], "proposal": r["proposal"], "rawDetsec": raw_geom["DETSEC"],
                    "scienceDetsec": science_det, "quadrants": quadrants, "geometry": full[0] if agree else None})
supported = [item.get("geometry") for item in results]
qualified = len(supported) == 3 and supported[0] is not None and all(g == supported[0] for g in supported)
print(json.dumps({"schema": settings["schema"], "protocolSha256": sha(plan_bytes),
                  "rawReceiptSha256": sha(raw_receipt), "results": results,
                  "geometryQualifiedForTheseThreePairs": qualified,
                  "scientificClosure": False, "nativeStarted": False}, indent=2, sort_keys=True))
