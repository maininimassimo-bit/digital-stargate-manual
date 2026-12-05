"""Bound the A826 archival contrast while allowing a different pose set per channel."""
from hashlib import file_digest
import json
from pathlib import Path
import sys
import warnings

root, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
from astropy import units as u
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS

warnings.filterwarnings("ignore", category=FITSFixedWarning)
TOLERANCE = .05
CENTRE = 2


def pinned(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Hash differs for {path.name}")
    return path


def wavelengths(hdr):
    spectral = WCS(hdr).spectral
    coordinates = spectral.pixel_to_world_values(np.arange(hdr["NAXIS3"]))
    return (coordinates * u.Unit(spectral.world_axis_units[0])).to_value(u.AA)


def aligned(data, stat, x, y, mode):
    if mode == "nearest":
        terms = [(np.rint(x).astype(int), np.rint(y).astype(int), np.ones(x.shape))]
    else:
        x = np.where(np.abs(x-np.rint(x)) < 1e-7, np.rint(x), x)
        y = np.where(np.abs(y-np.rint(y)) < 1e-7, np.rint(y), y)
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        dx, dy = x-i, y-j
        terms = [(i,j,(1-dx)*(1-dy)), (i+1,j,dx*(1-dy)),
                 (i,j+1,(1-dx)*dy), (i+1,j+1,dx*dy)]
    answer = np.zeros((data.shape[0], *x.shape))
    valid = np.ones_like(answer, dtype=bool)
    for i, j, weight in terms:
        inside = (i >= 0) & (i < data.shape[-1]) & (j >= 0) & (j < data.shape[-2])
        i, j = np.clip(i,0,data.shape[-1]-1), np.clip(j,0,data.shape[-2]-1)
        flux, noise = data[:, j, i], stat[:, j, i]
        usable = inside & np.isfinite(flux) & np.isfinite(noise) & (noise > 0)
        valid &= usable | (weight <= 1e-10)
        answer += np.where(usable, flux, 0.) * weight
    return answer, valid


def interval(flux, valid, half):
    lower = np.min(np.where(valid, flux, np.inf), axis=0)
    upper = np.max(np.where(valid, flux, -np.inf), axis=0)
    channels = [CENTRE-half, CENTRE, CENTRE+half]
    covered = valid[:, channels].any(axis=0).all(axis=0)
    low = lower[CENTRE]-.5*(upper[channels[0]]+upper[channels[2]])
    high = upper[CENTRE]-.5*(lower[channels[0]]+lower[channels[2]])
    return low, high, covered


def counts(region, actual, model):
    low, high, covered = model
    matched = region & covered
    below, above = matched & (actual < low-TOLERANCE), matched & (actual > high+TOLERANCE)
    distances = np.concatenate(((low-actual)[below], (actual-high)[above]))
    return {"pixels": int(matched.sum()), "below": int(below.sum()), "above": int(above.sum()),
            "medianDistanceOutside": float(np.median(distances)) if distances.size else None}


# No individual pose has a triplet, yet their union has a valid independent mixture.
fixture = np.array([[1.,2.,6.,2.,1.],[3.,5.,4.,5.,3.]])[:,:,None,None]
mask = np.ones(fixture.shape,dtype=bool)
mask[0,2] = mask[1,0] = False
low, high, union = interval(fixture,mask,2)
if not union.item() or low.item()!=2. or high.item()!=3.:
    raise ValueError("The disjoint support fixture has the wrong analytic interval")
if interval(fixture,np.broadcast_to(mask.all(axis=1,keepdims=True),mask.shape),2)[2].any():
    raise ValueError("The five-channel fixture should have no complete individual pose")

catalog = root/"BKL046-30Dor-A826-proiezione-IFU24-20261204"
manifest_sha = "8e0b180a690bb6c23cffc615c025a68b041ef84d0b18bb4050a072de77e04290"
records = json.loads(pinned(catalog/"acquisizione.json", manifest_sha).read_bytes())
window = root/"BKL046-30Dor-A826-finestra-combinazione-20261205/griglia-eso-verificata"
window_sha = "cd2106b1eb54af94d1ade1faa26dc108a11a65bc4beb60aebd4d1bfbd25a7735"
reference = pinned(window/"eso-reference-window.fits", window_sha)
with fits.open(reference,memmap=True) as hdus:
    hdr = hdus["DATA"].header
    combined = hdus["DATA"].data[3:8].astype(float)
    stat = hdus["STAT"].data[3:8].astype(float)
    grid = wavelengths(hdr)[3:8]
    units = tuple(hdus[name].header["BUNIT"] for name in ("DATA","STAT"))
    yy,xx = np.indices(combined.shape[1:])
    sky = WCS(hdr).celestial.pixel_to_world(xx,yy)
distance = np.hypot(xx-224,yy-288)*.2
regions = {"target25": (abs(xx-224)<=2)&(abs(yy-288)<=2),
           "annulus1.5-6": (distance>=1.5)&(distance<6),
           "annulus6-10": (distance>=6)&(distance<10)}
modes = {key:[] for key in ("nearest","bilinear")}
for item in records:
    with fits.open(pinned(catalog/item["name"],item["sha256"]),memmap=True) as hdus:
        hdr = hdus["DATA"].header
        if hdus[0].header["PROV1"] != item["raw"]+".fits" or hdus[0].header["ARCFILE"] != item["id"]+".fits":
            raise ValueError("Wrong pose provenance")
        if hdr["CTYPE3"]!="AWAV" or not np.allclose(wavelengths(hdr),grid,rtol=0,atol=.01):
            raise ValueError("Wrong pose spectral sampling")
        if tuple(hdus[name].header["BUNIT"] for name in ("DATA","STAT"))!=units:
            raise ValueError("Wrong flux or variance unit")
        x,y = WCS(hdr).celestial.world_to_pixel(sky)
        if not (np.isfinite(x).all() and np.isfinite(y).all()):
            raise ValueError("Nonfinite spatial projection")
        for mode, stack in modes.items():
            stack.append(aligned(hdus["DATA"].data,hdus["STAT"].data,x,y,mode))

verified = {}
reference_valid = np.isfinite(combined)&np.isfinite(stat)&(stat>0)
for mode, stack in modes.items():
    images = np.stack([image for image,_ in stack])
    valid = np.stack([mask for _,mask in stack])
    all_five = np.broadcast_to(valid.all(axis=1,keepdims=True),valid.shape)
    for half in (1,2):
        channels = [CENTRE-half,CENTRE,CENTRE+half]
        actual = combined[CENTRE]-.5*(combined[channels[0]]+combined[channels[2]])
        strict = interval(images,all_five,half)
        flexible = interval(images,valid,half)
        lo,hi,shared = strict
        if np.any(shared & (~flexible[2] | (flexible[0]>lo+1e-8) | (flexible[1]<hi-1e-8))):
            raise ValueError("Relaxed support narrowed a strict interval")
        for name,region in regions.items():
            area = region & reference_valid[channels].all(axis=0)
            verified[f"{mode}/{half}/{name}"] = {
                "completePose": counts(area,actual,strict),
                "perChannel": counts(area,actual,flexible),
                "perChannelOnCompletePosePixels": counts(area & shared,actual,flexible),
                "referencePixels": int(area.sum()),
            }

report = {"schema": "BKL046_A826_PER_CHANNEL_ARCHIVE_CONVEX_ENVELOPE_V1",
          "poseManifestSha256": manifest_sha, "referenceWindowSha256": window_sha,
          "airWavelengthsAngstrom": grid.tolist(), "tolerance": TOLERANCE,
          "results": verified, "scientificEquivalenceVerified": False}
with output.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")
