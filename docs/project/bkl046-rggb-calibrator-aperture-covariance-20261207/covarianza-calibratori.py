"""Measure pre-demosaic aperture covariance in independent paired calibration frames."""
from hashlib import file_digest, sha256
from io import BytesIO
from itertools import product
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

PINS = {"m8Protocol": "232c4d2325a9fb8f1af064cc3b405f5b6595d9888ed2beaf1f21b135318c2e2b",
        "m8Members": "65f914e2830af1c9152322c80970461c72bba7e9fdd9fe86f44b3069f9e8b5bc",
        "icMembers": "582a3adcdeb5509b4c4e9434b252726cf0473c86fdd6da272a69aa4358bc705f",
        "icArchive": "4a0c4142d8d0e7b056ec9b46046eec78fe6fc149aabf3c028923f81d6851f0a0"}
SIZE = 128
MASK_MIN = 32
SHAPES = ((1,8),(8,1),(4,4),(8,8))
SEED = 460841

def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return json.loads(value)

def zip_open(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"{path.name}: changed container")
    return ZipFile(path)

def member(z, path, digest):
    data = z.read(path)
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path}: changed member")
    return data

base, packages, dll, output = map(Path, sys.argv[1:])
m8root = base/"BKL046-CFA-M8-M20-calibratori-v1"
ic = base/"BKL046-CFA-IC1805-v1"
wheel = ic/"rawpy-wheel"
handles = [os.add_dll_directory(str(wheel/"rawpy")), os.add_dll_directory(str(dll))]
sys.path[:0] = [str(wheel), str(packages)]
import astropy
from astropy.io import fits
import numpy as np
import rawpy

if (np.__version__, astropy.__version__, rawpy.__version__, tuple(rawpy.libraw_version)) != ("2.3.5","7.2.0","0.25.1",(0,21,4)):
    raise ValueError("Unexpected scientific runtime")
rng = np.random.default_rng(SEED)

def stamps(frame, coords):
    tiles = np.asarray([frame[y:y+SIZE, x:x+SIZE] for y,x in coords], dtype=float)
    if tiles.shape != (9,SIZE,SIZE) or not np.isfinite(tiles).all():
        raise ValueError("Invalid tiles")
    return tiles

def m8_tiles(z, record, coords):
    raw = member(z, record["file"], record["sha256"])
    with fits.open(BytesIO(raw), memmap=False, uint=True) as hdus:
        h = hdus[0].header
        if (h["INSTRUME"], h["BAYERPAT"], h["GAIN"], h["OFFSET"], h["EXPTIME"], h["DATE-OBS"]) != (
            "ZWO ASI2600MC Pro","RGGB",100,50,record["exposureS"],record["date"]):
            raise ValueError("FITS acquisition identity differs")
        return stamps(hdus[0].data, coords)

def ic_tiles(z, record, coords):
    raw = member(z, record["member"], record["sha256"])
    with rawpy.imread(BytesIO(raw)) as image:
        pattern = bytes(image.color_desc[index] for index in image.raw_colors_visible[:2,:2].ravel())
        frame = image.raw_image_visible
        if pattern != b"RGGB" or frame.shape != (2602,3908):
            raise ValueError("CR2 mosaic identity differs")
        return stamps(frame, coords)

def blocks(grid, shape):
    y,x = grid.shape
    h,w = shape
    return grid.reshape(y//h,h,x//w,w).transpose(0,2,1,3).reshape(-1,h*w)

def measure(frame, good):
    rows = {}
    for h,w in SHAPES:
        label = f"{h}x{w}"
        keep = blocks(good,(h,w)).all(axis=1)
        if keep.sum() < 32:
            rows[label] = {"state":"APERTURES_INSUFFICIENT","apertures":int(keep.sum())}
            continue
        data = blocks(frame,(h,w))[keep]
        noise = data.var()
        if noise <= 0:
            rows[label] = {"state":"NONPOSITIVE_PIXEL_VARIANCE","apertures":len(data)}
            continue
        shuffle = rng.permutation(data.ravel()).reshape(data.shape)
        rows[label] = {"state":"MEASURED","apertures":len(data),
                       "varianceRatio":float(np.var(data.sum(axis=1))/(h*w*noise)),
                       "permutedRatio":float(np.var(shuffle.sum(axis=1))/(h*w*noise)),
                       "pixelVariancePerExposureAdu2":float(noise/2)}
    return rows

def analyze(stack, ids, coords, excluded):
    if len(stack) != len(ids) or len(set(ids)) != len(ids) or len(stack) < 10:
        raise ValueError("Unexpected calibration roster")
    corpus = np.asarray(stack)
    pairs = []
    for i in range(0,len(corpus)-1,2):
        control = np.median(np.delete(corpus,[i,i+1],axis=0),axis=0)
        diff = corpus[i]-corpus[i+1]
        tiles = []
        for j,(dy,dx) in enumerate(coords):
            tile, typical = diff[j], control[j]
            mask = np.ones_like(tile, dtype=bool)
            stages = {}
            centered = tile.copy()
            for color,(y,x) in zip(("R","G1","G2","B"),product(range(2),repeat=2),strict=True):
                ix = np.s_[y::2,x::2]
                source = typical[ix]
                median = np.median(source)
                threshold = max(MASK_MIN,10*1.4826*np.median(np.abs(source-median)))
                use = np.abs(source-median)<=threshold
                if use.sum() < 0.75*use.size:
                    raise ValueError("Mask removes excessive parity coverage")
                mask[ix] = use
                centered[ix] -= np.median(tile[ix][use])
                stages[color] = measure(centered[ix],use)
            stages["mosaicParityCentered"] = measure(centered,mask)
            tiles.append({"originYX":[dy,dx],"validFraction":float(mask.mean()),"planes":stages})
        pairs.append({"members":ids[i:i+2],"tiles":tiles})
    summaries = {}
    patterns = ("R","G1","G2","B","mosaicParityCentered")
    for color in patterns:
        summaries[color] = {}
        for h,w in SHAPES:
            label=f"{h}x{w}"
            values = [t["planes"][color][label] for pair in pairs for t in pair["tiles"]]
            good = [v for v in values if v["state"]=="MEASURED"]
            summaries[color][label] = {"tilePairCount":len(good),"failedTilePairs":len(values)-len(good)}
            if good:
                summaries[color][label].update({k+"P10P50P90":np.percentile([v[k] for v in good],[10,50,90]).tolist()
                    for k in ("varianceRatio","permutedRatio","pixelVariancePerExposureAdu2")})
    return {"pairs":pairs,"summary":summaries,"unpairedEligible":ids[-1:] if len(ids)%2 else [],
            "excludedMetadataMembers":excluded}

p = checked(m8root/"protocollo.json",PINS["m8Protocol"])
m8_manifest = checked(m8root/"riscontro.json",PINS["m8Members"])
if m8_manifest["protocolSha256"] != PINS["m8Protocol"]:
    raise ValueError("Changed M8/M20 provenance")
m8_coords = list(product(p["positionsY"],p["positionsX"]))
m8 = {}
for group in ("dark","shortDark"):
    filename,pin = p["archivePins"][group]
    records = sorted(m8_manifest["sourceMembers"][group], key=lambda row:row["date"])
    with zip_open(m8root/filename,pin) as z:
        stack = [m8_tiles(z,r,m8_coords) for r in records]
    m8[group] = analyze(stack,[r["file"] for r in records],m8_coords,[])
ic_manifest = checked(ic/"riscontro.json",PINS["icMembers"])
ic_coords = list(product([456,1236,2016],[716,1890,3062]))
heart = {}
with zip_open(ic/"HeartNebula.zip",PINS["icArchive"]) as z:
    for group,exposure in (("biases",1),("darks",60)):
        records = sorted(ic_manifest["inputs"][group],key=lambda row:row["dateTimeOriginal"])
        accepted = [r for r in records if r["iso"]==800 and r["secondsNumerator"]==exposure and r["secondsDenominator"]==1]
        stack = [ic_tiles(z,r,ic_coords) for r in accepted]
        heart[group] = analyze(stack,[r["member"] for r in accepted],ic_coords,
                              [r["member"] for r in records if r not in accepted])
report = {"schema":"BKL046_RGGB_CALIBRATOR_APERTURE_COVARIANCE_V1","pins":PINS,
          "analysis":"Same-color planes and parity-centered mosaic, no interpolation or demosaicing.",
          "maskTrainingExcludesComparedExposurePair":True,"pairsAreDisjointWithinEachGroup":True,
          "apertureShapesInMeasuredPlanePixels":SHAPES,"positiveCorrelationFromSpecificProcessIdentified":False,
          "m8m20":m8,"ic1805":heart,"nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8",newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")
