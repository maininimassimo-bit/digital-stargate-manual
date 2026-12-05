"""Measure fixed-aperture count-rate feasibility for Gaia XP stars in WFC3."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import sys


PLAN_SHA = "b93bfa5587f8d1db3f3b2685d803d9b4f3d8c84d75d67073b97dcefc6b10bbc4"
COLUMNS = ["Source", "RA_ICRS", "DE_ICRS", "pmRA", "pmDE", "Gmag", "RUWE", "Solved", "XPcont"]


def read(path, pin):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def parse_catalog(raw, config):
    text = raw.decode("utf-8")
    keep = [x for x in text.splitlines() if x.strip() and not x.startswith("#")]
    table = list(csv.reader(keep, delimiter="\t"))
    if table[0] != COLUMNS or "#Name: I/355/gaiadr3" not in text:
        raise ValueError("Unexpected Gaia catalogue")
    items = table[3:]
    if not 0 < len(items) < 20000 or len({r[0] for r in items}) != len(items):
        raise ValueError("Unexpected Gaia catalogue size")
    with_coords = []
    for row in items:
        if len(row) != 9 or not row[0].strip().isdigit():
            raise ValueError("Invalid Gaia row")
        sid, ra, dec = row[0].strip(), float(row[1]), float(row[2])
        vals = [float(x) if x.strip() else np.nan for x in row[3:]]
        with_coords.append((sid,ra,dec,*vals))
    arr = np.asarray([row[1:] for row in with_coords])
    xyz = SkyCoord(ra=arr[:,0]*u.deg, dec=arr[:,1]*u.deg).cartesian.xyz.value.T
    nearest, _ = cKDTree(xyz).query(xyz, k=2)
    separation = np.rad2deg(2*np.arcsin(nearest[:,1]/2))*3600
    center = SkyCoord(*config["center"], unit="deg")
    actual_dist = center.separation(SkyCoord(ra=arr[:,0]*u.deg, dec=arr[:,1]*u.deg)).arcmin
    if np.max(actual_dist) > config["radiusArcmin"] + 1e-4:
        raise ValueError("Catalogue contains positions outside the cone")
    xp = arr[:,7]==1
    quality = np.isfinite(arr[:,2:6]).all(axis=1) & np.isin(arr[:,6], [31,95]) & (arr[:,5] <= 1.4)
    isolated = separation >= 0.6
    use = xp & quality & isolated
    return with_coords, use, separation, dict(
        catalogSources=len(items), xpListed=int(xp.sum()), xpQuality=int((xp&quality).sum()),
        xpQualityAndGaiaIsolated=int(use.sum()),
    )


def measure(image, err, dq, x, y, seconds, plan):
    radius = plan["annulusPixels"][-1]
    if not (np.isfinite(x) and np.isfinite(y) and radius+1 <= x < image.shape[1]-radius-1
            and radius+1 <= y < image.shape[0]-radius-1):
        return "outside", None, False
    ix, iy = int(round(x)), int(round(y))
    yr = np.arange(iy-radius,iy+radius+1)
    xr = np.arange(ix-radius,ix+radius+1)
    window = np.ix_(yr, xr)
    image_part, error_part, flags = image[window], err[window], dq[window]
    rr = (yr[:,None]-y)**2 + (xr[None,:]-x)**2
    core = rr <= plan["aperturePixels"]**2
    large = rr <= plan["largerAperturePixels"]**2
    bg = (rr >= plan["annulusPixels"][0]**2) & (rr <= radius**2)
    used = large | bg
    saturated = bool(np.any((flags[large].astype(np.uint32) & 256) != 0))
    if np.any(flags[used] != 0):
        return "DQ", None, saturated
    if not (np.isfinite(image_part[used]).all() and np.isfinite(error_part[used]).all()
            and np.all(error_part[used] > 0) and bg.sum() > 0):
        return "SCI_ERR", None, saturated
    masked = np.where(core, image_part, -np.inf)
    peak_row, peak_col = np.unravel_index(masked.argmax(), masked.shape)
    offset = float(np.sqrt(rr[peak_row, peak_col]))
    if offset > plan["maxPeakOffsetPixels"]:
        return "offset", None, saturated
    background = float(np.median(image_part[bg]))
    electrons = float(np.sum(image_part[core]-background))
    electrons_large = float(np.sum(image_part[large]-background))
    # Read-noise/Poisson ERR and an independent-pixel proxy for median-sky error.
    sky_var = np.sum(error_part[bg]**2) * np.pi/2 / int(bg.sum())**2
    var = np.sum(error_part[core]**2) + int(core.sum())**2*sky_var
    snr = float(electrons/np.sqrt(var))
    if min(electrons,electrons_large) <= 0 or snr < plan["minimumDiagonalSnr"]:
        return "signal", None, saturated
    return "measured", dict(rateElectronsPerSecond=electrons/seconds,
                            largeApertureElectronsPerSecond=electrons_large/seconds,
                            diagonalSnr=snr, peakOffsetPixels=offset), saturated


def observed_field(name, config, catalog, files, plan):
    records, use, separation, coverage = catalog
    relevant = [row for row, useit in zip(records, use, strict=True) if useit]
    ids = {row[0] for row in relevant}
    measurements = {row[0]:{} for row in relevant}
    all_common = ids.copy()
    info = []
    used_filters = set()
    for item in files:
        with fits.open(item, memmap=False) as data:
            h = data[0].header
            if h["PROPOSID"] != config["proposal"]:
                continue
            if h["IMAGETYP"] != "EXT":
                raise ValueError("Image is not external target exposure")
            f = h["FILTER"]
            if f in used_filters:
                raise ValueError("Duplicate observation per filter")
            used_filters.add(f)
            sci, = [entry for entry in data if entry.name=="SCI" and entry.header["CCDCHIP"]==plan["detectorChip"]]
            ver = sci.header["EXTVER"]
            science, err, dq = sci.data, data["ERR", ver].data, data["DQ", ver].data
            if sci.header["BUNIT"]!="ELECTRONS" or not science.shape==err.shape==dq.shape:
                raise ValueError("Unexpected science or auxiliary arrays")
            seconds = float(h["EXPTIME"])
            if not seconds > 0:
                raise ValueError("Invalid exposure time")
            epoch = Time((float(h["EXPSTART"])+float(h["EXPEND"]))/2, format="mjd").jyear
            candidates = np.asarray([row[1:5] for row in relevant]).reshape(-1,4)
            ra, dec, pmra, pmdec = candidates.T
            dt = epoch-2016.0
            sky = np.column_stack(((ra+pmra*dt/(3_600_000*np.cos(np.deg2rad(dec))))%360,
                                   dec+pmdec*dt/3_600_000))
            transform = WCS(sci.header, fobj=data)
            size = np.array(science.shape)[::-1]
            corners = transform.all_pix2world([[0,0],[0,size[1]-1],[size[0]-1,0],size-1],0)
            center = SkyCoord(*config["center"], unit="deg")
            if np.max(center.separation(SkyCoord(corners[:,0], corners[:,1], unit="deg")).arcmin) > config["radiusArcmin"]-0.01:
                raise ValueError("Input catalogue does not enclose selected chip")
            pixels = transform.all_world2pix(sky, 0, tolerance=1e-6, quiet=True)
            reason = Counter()
            inside = set()
            saturations = 0
            for rec, (x,y) in zip(relevant,pixels,strict=True):
                state, values, saturated = measure(science,err,dq,x,y,seconds,plan)
                reason[state] += 1
                saturations += int(saturated)
                if state!="outside":
                    inside.add(rec[0])
                if values is not None:
                    measurements[rec[0]][f] = values
            all_common &= inside
            info.append(dict(dataset=h["ROOTNAME"], filter=f, exposureSec=seconds,
                             status=dict(sorted(reason.items())), coreWithSaturation=saturations))
    if used_filters != set(plan["filters"]):
        raise ValueError(f"Incomplete filter set for {name}")
    common_measured = {sid: ms for sid, ms in measurements.items() if ms.keys()==used_filters}
    return dict(field=name, proposal=config["proposal"], **coverage,
                xpQualityIsolatedInCommonFootprint=len(all_common),
                measuredInAllThree=len(common_measured), exposures=sorted(info,key=lambda x:x["filter"]),
                measurements=common_measured)


def main(args):
    folder = args.directory
    plan = json.loads(read(folder/"protocollo.json", PLAN_SHA))
    receipt = json.loads(read(folder/"acquisizione-fits.json", plan["fitsReceiptSha256"]))
    files = []
    for item in receipt:
        path=folder/item["name"]
        with path.open("rb") as stream:
            if path.stat().st_size != item["bytes"] or hashlib.file_digest(stream,"sha256").hexdigest()!=item["sha256"]:
                raise ValueError("FITS receipt mismatch")
        files.append(path)
    if len(files)!=6:
        raise ValueError("Incorrect file count")
    return dict(schema=plan["schema"], planSha256=PLAN_SHA, detectorChip=plan["detectorChip"],
                fields=[observed_field(name, config,
                                       parse_catalog(read(folder/f"{name}-gaia-asu.tsv",config["catalogSha256"]),config),
                                       files, plan) for name, config in sorted(plan["gaia"].items())],
                independentPhotometricCalibrationValidated=False, scientificClosures=0)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--site",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    args=parser.parse_args()
    sys.path.insert(0,str(args.site.resolve()))
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS
    from scipy.spatial import cKDTree
    print(json.dumps(main(args),indent=2,allow_nan=False))