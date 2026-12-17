"""Measure a circular core width on common Gaia stars in native image pixels."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

runtime, hst_dir, decam_dir, gaia_file, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import astropy.units as u
from scipy.optimize import least_squares

def pinned_json(path, expected):
    value = path.read_bytes()
    assert sha256(value).hexdigest() == expected
    return json.loads(value)

stars = pinned_json(gaia_file, "84ffb8a8f4b6ecc67a5c11d1408805eb71e2d5818d0f10f0bd434a4f822acb2d")["data"]
hst = pinned_json(hst_dir / "ingressi.json", "84881cbc0167e8b2daf0e0843bd4d43a2c984c4e8a7ff2d6d81c91de799e4ec0")
assets = pinned_json(decam_dir / "ingressi.json", "12c3dc64597fdc6fde23bea332d0d42268f0b60b2e8324bb3598587024c05ef4")["assets"]
coords = SkyCoord([s["ra"] for s in stars]*u.deg, [s["dec"] for s in stars]*u.deg)
_, distance, _ = coords.match_to_catalog_sky(coords, nthneighbor=2)
indices = [i for i, star in enumerate(stars)
           if star["phot_g_mean_mag"] is not None and 16 <= star["phot_g_mean_mag"] <= 19.5
           and distance[i].arcsec >= 3]
records = {i: {} for i in indices}

def fit_core(data, dq, px, py, scale, hst_image):
    max_radius = .38 if hst_image else 2.1
    max_center = .14 if hst_image else .55
    stamp = int(np.ceil(max_radius / scale)) + 1
    ix, iy = int(round(px)), int(round(py))
    if not (stamp <= ix < data.shape[1]-stamp and stamp <= iy < data.shape[0]-stamp):
        return dict(state="OUTSIDE")
    section = (slice(iy-stamp, iy+stamp+1), slice(ix-stamp, ix+stamp+1))
    value = np.asarray(data[section], float)
    xx, yy = np.meshgrid((np.arange(ix-stamp, ix+stamp+1)-px)*scale,
                         (np.arange(iy-stamp, iy+stamp+1)-py)*scale)
    region = np.hypot(xx, yy) <= max_radius
    valid = region & np.isfinite(value)
    if dq is not None:
        central = np.hypot(xx, yy) <= .075
        if not central.any() or np.any(dq[section][central] != 0):
            return dict(state="CORE_DQ")
        valid &= dq[section] == 0
    if valid.sum() < max(20, .8*region.sum()):
        return dict(state="INSUFFICIENT_SUPPORT")
    x, y, z = xx[valid], yy[valid], value[valid]
    sky = z[np.hypot(x,y) >= .7*max_radius]
    level = float(np.median(sky))
    scatter = float(1.4826*np.median(np.abs(sky-level)))
    amp = float(np.max(z[np.hypot(x,y) <= max_center]) - level)
    if not np.isfinite(scatter) or scatter <= 0 or amp < 8 * scatter:
        return dict(state="LOW_PEAK_TO_BACKGROUND")
    z = (z-level)/amp

    def residual(p):
        a,b,c,height,xc,yc,sigma=p
        return a+b*x+c*y+height*np.exp(-((x-xc)**2+(y-yc)**2)/(2*sigma**2))-z

    lo, hi = (.024,.15) if hst_image else (.24,1.3)
    result = least_squares(residual, [0,0,0,1,0,0,(lo+hi)/2],
                           bounds=([-np.inf]*3+[0,-max_center,-max_center,lo],
                                   [np.inf]*4+[max_center,max_center,hi]),
                           loss="soft_l1", f_scale=max(scatter/amp,.03), max_nfev=100)
    _,_,_,height,x0,y0,sigma=result.x
    offset = float(np.hypot(x0,y0))
    rms = float(np.sqrt(np.mean(result.fun**2)))
    if not result.success or result.active_mask.any() or offset > .9*max_center or rms > .18:
        return dict(state="FIT_NOT_ACCEPTED", rmsRelativeToPeak=rms, offsetArcsec=offset)
    return dict(state="MEASURED", fwhmArcsec=float(sigma*np.sqrt(8*np.log(2))),
                peakToBackground=float(height*amp/scatter),
                rmsRelativeToPeak=rms, offsetArcsec=offset)

for folder,row,hst_image in ([(hst_dir,r,True) for r in hst] +
                             [(decam_dir,r,False) for r in assets if r["product"] == "N662"]):
    path = folder / row["file" if hst_image else "name"]
    assert path.stat().st_size == row["bytes"]
    with path.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == row["sha256"]
    key = row["root" if hst_image else "tile"]
    with fits.open(path,memmap=not hst_image) as hdus:
        sci=next(h for h in hdus if h.name=="SCI" and h.header["CCDCHIP"]==2) if hst_image else hdus[0]
        dq = hdus["DQ",sci.ver].data if hst_image else None
        wcs=WCS(sci.header,hdus).celestial
        scales=proj_plane_pixel_scales(wcs)*3600
        assert max(scales)/min(scales)<1.12
        scale=float(np.sqrt(np.prod(scales)))
        px,py=wcs.world_to_pixel(coords[indices])
        for i,x,y in zip(indices,px,py,strict=True):
            records[i][key] = fit_core(sci.data,dq,x,y,scale,hst_image) if np.isfinite(x+y) else dict(state="OUTSIDE")
rows=[dict(gaiaId=str(stars[i]["source_id"]), g=stars[i]["phot_g_mean_mag"],
           ra=stars[i]["ra"],dec=stars[i]["dec"], images=records[i]) for i in indices]
common=[row for row in rows if all(item["state"]=="MEASURED" for item in row["images"].values())]
with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema="BKL046_30DOR_COMMON_CORE_WIDTH_V1", candidates=rows,
                   commonCount=len(common), gaiaEpochPropagated=False, onlyGaussianCore=True,
                   finalContinuumSubtractedPsfMeasured=False, nativeExecutions=0),
              stream, sort_keys=True, indent=2, allow_nan=False)
    stream.write("\n")
