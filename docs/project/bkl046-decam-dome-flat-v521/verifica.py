import hashlib
import itertools
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits


def sha(value):
    return hashlib.sha256(value).hexdigest()


protocol = (here / "protocollo-misura.json").read_bytes()
settings = json.loads(protocol)
receipt = (here / "acquisizione.json").read_bytes()
if sha(receipt) != settings["acquisitionSha256"]:
    raise ValueError("Ricevuta acquisizione difforme")


def section(value):
    matched = re.fullmatch(r"\[(\d+):(\d+),(\d+):(\d+)\]", value)
    if matched is None:
        raise ValueError("Sezione FITS difforme")
    x0, x1, y0, y1 = map(int, matched.groups())
    return slice(y0 - 1, y1), slice(x0 - 1, x1)


yb, xb = np.indices((256, 128))
y, x = yb * 16 + 8, xb * 16 + 8
distance = np.minimum.reduce([y, 4096 - y, x, 2048 - x])
center = distance >= 256
regions = {f"{a}-{b}": (distance >= a) & (distance < b)
           for a, b in ((0, 64), (64, 128), (128, 256))}
regions["center"] = center
groups = defaultdict(list)
levels = []
for record in json.loads(receipt)["records"]:
    path = here / record["file"]
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != record["sha256"]:
            raise ValueError("FITS difforme")
    with fits.open(path, memmap=False) as image:
        ext = image["S12"]
        raw = ext.data.astype(np.float32)
        h = ext.header
        if h["DETSEC"] != "[10241:12288,18433:22528]" or h["CCDNUM"] != 23:
            raise ValueError("Detector difforme")
        sections = {key: section(h[key]) for key in ("DATASEC", "DATASECA", "DATASECB", "BIASSECA", "BIASSECB")}
    (yb_data, xb_data), (ya_data, xa_data) = sections["DATASECB"], sections["DATASECA"]
    if yb_data != ya_data or sections["DATASEC"] != (ya_data, slice(xb_data.start, xa_data.stop)) or xb_data.stop != xa_data.start:
        raise ValueError("Partizione amplificatori difforme")
    halves, norms = [], []
    for amplifier in ("B", "A"):
        active = raw[sections[f"DATASEC{amplifier}"]]
        overscan = raw[sections[f"BIASSEC{amplifier}"]]
        if active.shape != (4096, 1024) or overscan.shape != (4096, 50):
            raise ValueError("Geometria amplificatore difforme")
        corrected = active - np.median(overscan, axis=1, keepdims=True)
        valid = np.isfinite(corrected) & (corrected > 0) & (active < 30000)
        n = valid.reshape(256, 16, 64, 16).sum(axis=(1, 3))
        blocks = np.full((256, 64), np.nan)
        usable = n >= 231
        pixels = np.where(valid, corrected, np.nan).reshape(256, 16, 64, 16).transpose(0, 2, 1, 3)
        blocks[usable] = np.nanmedian(pixels[usable], axis=(1, 2))
        central_half = center[:, :64] if amplifier == "B" else center[:, 64:]
        if int((central_half & usable).sum()) < .8 * int(central_half.sum()):
            raise ValueError(f"Copertura centrale insufficiente: {record['window']} {amplifier}, {int((central_half & usable).sum())}")
        norm = float(np.nanmedian(blocks[central_half]))

        if not 0 < norm < 30000:
            raise ValueError("Livello di normalizzazione difforme")
        halves.append(blocks.astype(np.float64) / norm)
        norms.append(norm)
    groups[record["window"]].append(np.concatenate(halves, axis=1))
    levels.append({"window": record["window"], "archiveMd5": record["archiveMd5"],
                   "centralAduBThenA": norms})


def compare(reference, target):
    relative = target / reference - 1
    result = {}
    for key, region in regions.items():
        values = relative[region & np.isfinite(relative)]
        coverage = len(values) / int(region.sum())
        result[key] = {"blocks": len(values), "coverage": coverage,
                       "p95AbsoluteFraction": float(np.quantile(np.abs(values), .95)) if coverage >= .8 else None,
                       "medianSignedFraction": float(np.median(values)) if coverage >= .8 else None}
    return result


if len(groups) != 3 or any(len(maps) != 2 for maps in groups.values()):
    raise ValueError("Copertura tra notti difforme")
initial = {label: compare(*maps) for label, maps in groups.items()}
averages = {label: np.mean(maps, axis=0) for label, maps in groups.items()}
across = [{"reference": ref, "target": target, "bands": compare(averages[ref], averages[target])}
          for ref, target in itertools.combinations(sorted(averages), 2)]
print(json.dumps({"schema": settings["schema"], "protocolSha256": sha(protocol),
                  "withinNight": initial, "betweenNights": across, "levels": levels,
                  "nativeStarted": False, "scientificClosure": False}, indent=2, sort_keys=True))
