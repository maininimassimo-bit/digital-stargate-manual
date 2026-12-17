"""Measure geometry-only sensitivity of the archived MUSE aperture."""
from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
import sys

import astropy.units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np


cube, reference = map(Path, sys.argv[1:])
pins = {
    cube: "09937c86aa014aa123f3f2f8635be1db35215d2b776837336fc2c2aa41377971",
    reference: "a76b13b37427cd30b6b1a992d80c10a7d9c0a3ee4d2010b1954cd57c3300fe93",
}
for path, pin in pins.items():
    with path.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == pin, path.name
prior = json.loads(reference.read_bytes())
baseline, = [item for item in prior["muse"] if item["radiusArcsec"] == 17.65]
center = SkyCoord(*prior["centerDeg"], unit="deg")
lines = np.array([6548.05, 6562.80, 6583.45])
shift, sigma = baseline["relativeShiftAngstrom"], baseline["gaussianSigmaAngstrom"]


def smoothed_weights(aperture, fwhm, scales):
    weights = aperture.astype(float)
    if fwhm == 0:
        return weights
    for axis, scale in enumerate(scales[::-1]):
        width = fwhm / (np.sqrt(8*np.log(2))*scale)
        n = int(np.ceil(4*width))
        points = np.arange(-n, n+1)
        kernel = np.exp(-0.5*(points/width)**2)
        kernel /= kernel.sum()
        weights = np.apply_along_axis(lambda vector: np.convolve(vector, kernel, mode="same"),
                                      axis, weights)
    return weights


def ratios(wave, flux, variance):
    delta = wave[:, None] - lines
    gaussian = np.exp(-0.5*((delta-shift)/sigma)**2)/(sigma*np.sqrt(2*np.pi))
    x = (wave-lines[1])/20
    design = np.c_[np.ones(len(wave)), x, gaussian]
    weights = 1/np.sqrt(variance)
    beta = np.linalg.lstsq(design*weights[:, None], flux*weights, rcond=None)[0]
    flat = flux - beta[0] - beta[1]*x
    integrated = []
    for line in lines+shift:
        low, high = line-3.75, line+3.75
        points = np.r_[low,wave[(wave>low)&(wave<high)],high]
        integrated.append(float(np.trapezoid(np.interp(points,wave,flat),points)))
    assert min(beta[2:]) > 0 and min(integrated) > 0
    return float(beta[4]/beta[3]), integrated[2]/integrated[1]


rows = []
with fits.open(cube, memmap=True) as hdus:
    hdr = hdus["DATA"].header
    assert (hdr["CTYPE3"],hdr["CUNIT3"]) == ("AWAV","Angstrom")
    wcs = WCS(hdr).celestial
    scales = proj_plane_pixel_scales(wcs)*3600
    data, variance = hdus["DATA"].data,hdus["STAT"].data
    wave = hdr["CRVAL3"]+(np.arange(data.shape[0])+1-hdr["CRPIX3"])*hdr["CD3_3"]
    band = np.min(np.abs(wave[:,None]-lines),axis=1)<=6.5
    wave = wave[band]
    assert len(wave) == 31
    data, variance = data[band],variance[band]
    ok = (np.isfinite(data)&np.isfinite(variance)&(variance>0)).all(axis=0)
    flux_matrix = np.ascontiguousarray(data[:,ok],dtype=float)
    var_matrix = np.ascontiguousarray(variance[:,ok],dtype=float)
    y,x = np.indices(ok.shape)
    coords = wcs.pixel_to_world(x,y)
    for dx,dy in product((-2,-1,0,1,2),repeat=2):
        displaced = center.spherical_offsets_by(dx*u.arcsec,dy*u.arcsec)
        aperture = coords.separation(displaced).arcsec <= 17.65
        for fwhm in (0,1.5,2.5):
            kernel = smoothed_weights(aperture,fwhm,scales)
            weight = kernel[ok]
            coverage = weight.sum()/aperture.sum()
            assert coverage > .995
            fit,window = ratios(wave,flux_matrix @ weight,var_matrix @ (weight**2))
            rows.append(dict(offsetArcsec=[dx,dy],addedGaussianFwhmArcsec=fwhm,
                             retainedWeight=float(coverage),fitRatio=fit,windowRatio=window))

nominal, = [row for row in rows if row["offsetArcsec"] == [0,0] and row["addedGaussianFwhmArcsec"] == 0]
assert np.isclose(nominal["fitRatio"],baseline["nii6583ToHalpha"],rtol=0,atol=1e-12)
assert np.isclose(nominal["windowRatio"],baseline["integratedWindowRatio"],rtol=0,atol=1e-12)
summary = {}
for key,lvm in (("fitRatio","nii6583ToHalpha"),("windowRatio","integratedWindowRatio")):
    low,high = map(float,(min(row[key] for row in rows),max(row[key] for row in rows)))
    reference = prior["lvm"][lvm]
    summary[key] = dict(min=low,max=high,lvm=reference,closestToLvm=min(abs(row[key]-reference) for row in rows))
print(json.dumps(dict(fiber=1658, tested=len(rows), minimumRetainedWeight=min(row["retainedWeight"] for row in rows),
                      summary=summary, scenarios=rows, psfMeasured=False, spatialCovarianceIncluded=False,
                      nominalReproduced=True, scientificClosure=False),sort_keys=True))
