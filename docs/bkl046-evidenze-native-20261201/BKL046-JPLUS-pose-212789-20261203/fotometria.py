import argparse
import hashlib
import json
import sys
import warnings
from itertools import product
from pathlib import Path
from statistics import median, stdev

parser = argparse.ArgumentParser()
parser.add_argument("runtime", type=Path)
parser.add_argument("frames", type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.runtime))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
from astropy.wcs.utils import proj_plane_pixel_scales, skycoord_to_pixel

warnings.filterwarnings("ignore", category=FITSFixedWarning)

RADII = (1.5, 2.25, 3.0)
STARS = {"418": (181.36450766713503, 30.102226978621747),
         "612": (180.80881976105175, 30.1305369388071)}
CATALOG = 0.0103

def weights(xx, yy, x, y, radius):
    out = np.zeros_like(xx, dtype=float)
    for sx, sy in product((np.arange(8) + 0.5) / 8 - 0.5, repeat=2):
        out += (xx + sx - x)**2 + (yy + sy - y)**2 <= radius**2
    return out / 64

def sky_level(values):
    for _ in range(3):
        center = np.median(values)
        spread = 1.4826 * np.median(abs(values - center))
        if spread == 0:
            break
        values = values[abs(values - center) <= 3 * spread]
    if len(values) < 80:
        raise ValueError("Too few usable sky pixels")
    return float(np.median(values)), len(values)

def sample(hdus, coords):
    image = hdus["IMAGE"]
    wcs = WCS(image.header).celestial
    x, y = map(float, skycoord_to_pixel(SkyCoord(*coords, unit="deg"), wcs, origin=0))
    scale = np.sqrt(np.prod(proj_plane_pixel_scales(wcs))) * 3600
    ix, iy = round(x), round(y)
    yy, xx = np.mgrid[iy-34:iy+35, ix-34:ix+35]
    region = np.s_[iy-34:iy+35, ix-34:ix+35]
    data = np.asarray(image.section[region], dtype=float)
    mask = hdus["MASKED_PIXELS"].section[region]
    model_mask = hdus["MASK_MODEL"].section[region]
    background = np.asarray(hdus["BACKGROUND_MODEL"].section[region], dtype=float)
    residual = data - background
    dist = np.hypot(xx-x, yy-y)*scale
    finite = np.isfinite(data) & np.isfinite(background)
    clear = finite & (mask == 0) & (model_mask == 0)
    flagged_source = finite & (mask == 64) & (model_mask == 320)
    sky = clear & (dist >= 6) & (dist < 9)
    local, local_count = sky_level(data[sky])
    corrected, corrected_count = sky_level(residual[sky])
    apertures = []
    for radius in RADII:
        w = weights(xx, yy, x, y, radius / scale)
        support = w > 0
        valid = support & (clear | flagged_source)
        if not np.all(valid[support]):
            raise ValueError("Unexpected mask or nonfinite value in aperture")
        area = w[support].sum()
        if np.max(data[support]) >= image.header["SATURATE"]:
            raise ValueError("Saturated aperture")
        blank = []
        for angle in np.linspace(0, 2*np.pi, 8, endpoint=False):
            bw = weights(xx, yy, x+12*np.cos(angle)/scale, y+12*np.sin(angle)/scale, radius/scale)
            use = bw > 0
            if np.all(clear[use]):
                blank.append(float(np.dot(bw[use], data[use] - local)))
        apertures.append({
            "radiusArcsec": radius, "strictClearAreaFraction": float(w[clear].sum()/area),
            "mask64AreaFraction": float(w[flagged_source].sum()/area),
            "fluxLocal": float(np.dot(w[valid], data[valid] - local)),
            "fluxModelResidual": float(np.dot(w[valid], residual[valid] - corrected)),
            "peak": float(np.max(data[support])),
            "blankApertures": len(blank),
            "blankScatterLocal": stdev(blank) if len(blank) >= 4 else None,
        })
    return {"xy": [x, y], "scaleArcsecPerPixel": scale, "skyCounts": [local_count, corrected_count],
            "skyLevels": [local, corrected], "apertures": apertures}

def differential(measurement, index, mode):
    first, second = (measurement["sources"][name]["apertures"][index][mode] for name in STARS)
    if min(first, second) <= 0:
        raise ValueError("Nonpositive flux")
    return float(-2.5 * np.log10(second/first))

def summarize(frames):
    summaries = []
    for i, radius in enumerate(RADII):
        modes = {}
        for mode in ("fluxLocal", "fluxModelResidual"):
            a, b = ([differential(m, i, mode) for m in frames if m["band"] == band]
                    for band in ("J0378", "J0395"))
            if len(a) != 3 or len(b) != 3:
                raise ValueError("Expected three exposures per band")
            paired = [x-y for x, y in zip(a, b)]
            cross = [x-y for x, y in product(a,b)]
            modes[mode] = {"J0378": a, "J0395": b, "paired": paired,
                           "pairedMedian": median(paired), "pairedStdev": stdev(paired),
                           "allPairingsRange": [min(cross), max(cross)]}
        summaries.append({"radiusArcsec": radius, "catalogCorrectedDiameter3ArcsecReference": CATALOG, **modes})
    return summaries

manifest = args.frames / "acquisizione.json"
manifest_hash = hashlib.sha256(manifest.read_bytes()).hexdigest()
frames = []
for frame in sorted(json.loads(manifest.read_bytes())["files"], key=lambda f: f["name"]):
    path = args.frames / frame["filename"]
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != frame["sha256"]:
            raise ValueError("FITS differs from acquisition manifest")
    with fits.open(path) as hdus:
        header = hdus["IMAGE"].header
        frames.append({"id": frame["id"], "name": frame["name"],
                       "band": frame["band"], "utc": header["DATE-OBS"],
                       "sources": {name: sample(hdus, coord) for name, coord in STARS.items()}})
print(json.dumps({"manifestSha256": manifest_hash, "coordinatesICRS": STARS, "frames": frames,
                  "summary": summarize(frames)}, indent=2, allow_nan=False))