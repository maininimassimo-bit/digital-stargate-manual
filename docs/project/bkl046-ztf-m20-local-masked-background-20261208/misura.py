"""Measure masked native-pixel differences on a shared M20 sky grid."""
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, f"HASH {path.name}")
    return raw


def read_image(path, digest):
    raw = pinned(path, digest)
    if raw.startswith(bytes((31,139))):
        raw = gzip.decompress(raw)
    with fits.open(BytesIO(raw), memmap=False) as ff:
        image, header = ff[0].data, ff[0].header
        require(image.ndim == 2, f"IMAGE_SHAPE {path.name}")
    return image, header, WCS(header).celestial


def pixels(wcs, sky):
    coords = np.array(wcs.world_to_pixel(sky))
    require(np.isfinite(coords).all(), "WCS_NONFINITE")
    return coords


def in_bounds(coords, shape, margin=0):
    x, y = coords
    height, width = shape
    return (x >= margin) & (x < width - margin) & (y >= margin) & (y < height - margin)


def sample(science, mask, sky):
    image, h, wcs = science
    flags, mask_h, mask_wcs = mask
    identity = ("FIELDID","FILTERID","OBSJD","EXPTIME")
    require(all(h[key] == mask_h[key] for key in identity), "MASK_EXPOSURE")
    require((h["FIELDID"], h["CCDID"], h["QID"], h["FILTERID"], h["EXPTIME"]) ==
            (282,11,2,2,30), "SCIENCE_EXPOSURE")
    require(flags.dtype.kind in "iu", "MASK_NOT_INTEGER")
    science_coords = np.rint(pixels(wcs, sky)).astype(int)
    support = np.flatnonzero(in_bounds(science_coords, image.shape))
    px, py = science_coords[:, support]
    mask_native_float = pixels(mask_wcs, wcs.pixel_to_world(px, py))
    mask_native = np.rint(mask_native_float).astype(int)
    residual = float(np.max(np.abs(mask_native_float - mask_native)))
    require(residual < 0.02 and np.all(mask_native - science_coords[:, support] ==
                                       (mask_native - science_coords[:, support])[:, :1]),
            "MASK_NATIVE_GRID_MISMATCH")
    inside = in_bounds(mask_native, flags.shape, margin=1)
    support = support[inside]
    mx,my = mask_native[:,inside]
    good = np.ones(len(support), dtype=bool)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            good &= flags[my + dy, mx + dx] == 0
    data = np.full(len(sky), np.nan)
    sx, sy = science_coords[:,support[good]]
    data[support[good]] = image[sy,sx]
    return data, residual


def main(root, parent, output):
    protocol_raw = pinned(root / "protocollo.json",
                          "66a91edcb51e1b1e49d643ba62da80d649c5ac41ea2b28c48bd82c693478aad6")
    plan = json.loads(protocol_raw)
    baseline = json.loads(pinned(parent / "riscontro.json", plan["previousReportSha256"]))
    pair_ids = [{side:r[side] for side in ("bright","dark")} for r in baseline["completePairs"]]
    require(pair_ids == plan["pairs"], "PARENT_PAIR_SCOPE")
    selected = {ref for pair in pair_ids for ref in pair.values()}
    science = {r["ref"]:r["sha256"] for r in baseline["verifiedFootprints"]}
    masks = json.loads((root / "maschere.json").read_bytes())
    indexed = {r["ref"]:r for r in masks}
    require(len(indexed) == len(masks) and set(indexed) == selected, "MASK_SCOPE")
    recovery = json.loads((root / "recupero.json").read_bytes())
    require(indexed[recovery["ref"]].get("unavailable"), "MASK_RECOVERY_SCOPE")
    indexed[recovery["ref"]] = recovery

    inner, outer = plan["radiiArcsec"]
    extent = np.arange(-outer, outer + 1, plan["gridArcsec"])
    east,north = [a.ravel() for a in np.meshgrid(extent, extent)]
    radius = np.hypot(east,north)
    keep = (radius >= inner) & (radius <= outer)
    east,north = east[keep],north[keep]
    sector_count = plan["sectorCount"]
    sector = (np.arctan2(north,east) % (2*np.pi) * (sector_count / (2*np.pi))).astype(int)
    target = SkyCoord(*plan["target"], unit="deg", frame="icrs")
    sky = SkyCoord(east*u.arcsec, north*u.arcsec, frame=target.skyoffset_frame()).transform_to("icrs")

    values,residuals = {},{}
    for ref,item in indexed.items():
        if item.get("unavailable"):
            continue
        stem = f"ztf_{ref}_000282_zr_c11_o_q2"
        mask_name = stem + "_mskimg.fits"
        require(item["file"] == mask_name, "MASK_NAME")
        values[ref],residuals[ref] = sample(read_image(parent/(stem+"_sciimg.fits"),science[ref]),
                                           read_image(root/mask_name,item["sha256"]),sky)

    rows = []
    for pair in pair_ids:
        bright,dark = pair["bright"],pair["dark"]
        if bright not in values or dark not in values:
            rows.append(dict(**pair, status="MASK_UNAVAILABLE"))
            continue
        high,low = values[bright],values[dark]
        good = np.isfinite(high) & np.isfinite(low)
        fraction = float(good.mean())
        delta = high - low
        accepted = good.sum() >= plan["minimumSamples"] and fraction >= plan["minimumCommonFraction"]
        block_results = []
        for k in range(sector_count):
            block = good & (sector==k)
            count = int(block.sum())
            block_results.append(dict(sector=k, n=count,
                                      medianDifferenceDn=float(np.median(delta[block])) if count else None))
        results = dict(brightDn=float(np.median(high[good])), darkDn=float(np.median(low[good])),
                       differenceDn=float(np.median(delta[good])), spatialSectors=block_results) if accepted else {}
        rows.append(dict(**pair, nCommon=int(good.sum()), commonFraction=fraction,
                         status="MEASURED" if accepted else "INSUFFICIENT_SUPPORT", **results))
    result=dict(schema="BKL046_ZTF_M20_LOCAL_PAIRED_BACKGROUND_V1",
                protocolSha256=sha256(protocol_raw).hexdigest(), nSky=int(len(sky)),
                maxScienceToMaskResidualPixels=residuals, pairs=rows,
                nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        writer.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+"\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))