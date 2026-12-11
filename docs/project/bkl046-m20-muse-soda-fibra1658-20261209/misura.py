"""Compare integrated lines from a single matched aperture, ESO MUSE and LVM."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS


muse_file, lvm_file = map(Path, sys.argv[1:])
pins = ("09937c86aa014aa123f3f2f8635be1db35215d2b776837336fc2c2aa41377971",
        "a71a37ee4f3d4738f419144c0feb9dd1acbebba57c058819f9ddab66f3b645f1")
for file, expected in zip((muse_file, lvm_file), pins, strict=True):
    with file.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == expected, file.name
center = SkyCoord(270.5671810118, -22.9485297610, unit="deg")
air = np.array([6548.05, 6562.80, 6583.45])
vacuum = np.array([6549.86, 6564.61, 6585.27])


def estimate(wavelength, flux, variance, lines):
    choose = (np.min(np.abs(wavelength[:, None] - lines), axis=1) <= 6.5)
    choose &= np.isfinite(flux) & np.isfinite(variance) & (variance > 0)
    wave, y, error = wavelength[choose], flux[choose], np.sqrt(variance[choose])
    assert len(wave) > 25
    assert min(np.count_nonzero(abs(wave - line) <= 3.8) for line in lines) >= 5
    rows = (y / error)
    best = None
    for shift in np.linspace(-3.5, 3.5, 141):
        for sigma in np.linspace(.45, 1.85, 57):
            gaussian = np.exp(-.5 * ((wave[:, None] - lines - shift) / sigma) ** 2) / (sigma * np.sqrt(2*np.pi))
            matrix = np.column_stack((np.ones(len(wave)), (wave - lines[1])/20, gaussian))
            matrix = matrix / error[:, None]
            coefficient = np.linalg.lstsq(matrix, rows, rcond=None)[0]
            residual = matrix @ coefficient - rows
            score = float(residual @ residual)
            if best is None or score < best[0]:
                best = score, shift, sigma, coefficient, matrix
    score, shift, sigma, coefficient, matrix = best
    assert abs(shift) < 3.5 and .45 < sigma < 1.85 and all(coefficient[2:] > 0)
    fit_covariance = np.linalg.inv(matrix.T @ matrix)
    centers = lines + shift
    integrated = []
    baseline_removed = y - coefficient[0] - coefficient[1] * (wave - lines[1])/20
    for line in centers:
        low, high = line - 3.75, line + 3.75
        assert wave[0] < low and wave[-1] > high
        samples = np.r_[low, wave[(wave > low) & (wave < high)], high]
        integrated.append(float(np.trapezoid(np.interp(samples, wave, baseline_removed), samples)))
    assert min(integrated) > 0
    return dict(integratedWindowRatio=integrated[2]/integrated[1], integratedWindowFlux=integrated,
                relativeShiftAngstrom=float(shift), gaussianSigmaAngstrom=float(sigma),
                diagonalChiSquarePerDof=score/(len(wave)-7), spectralSamples=len(wave),
                lineFlux=list(map(float,coefficient[2:])), lineSnrDiagonal=list(map(float,coefficient[2:]/np.sqrt(np.diag(fit_covariance)[2:]))),
                nii6583ToHalpha=float(coefficient[4]/coefficient[3]),
                nii6548ToHalpha=float(coefficient[2]/coefficient[3]),
                niiDoubletRatio=float(coefficient[4]/coefficient[2]))


with fits.open(muse_file, memmap=True) as hdus:
    assert hdus[0].header["ARCFILE"] == "ADP.2016-07-19T06:16:41.288.fits"
    hdr = hdus["DATA"].header
    assert hdr["CTYPE3"] == "AWAV" and hdr["CUNIT3"] == "Angstrom"
    data, variance = hdus["DATA"].data, hdus["STAT"].data
    assert data.shape == variance.shape == (57,216,216)
    y, x = np.indices(data.shape[1:])
    separation = WCS(hdr).celestial.pixel_to_world(x,y).separation(center).arcsec
    wave = hdr["CRVAL3"] + (np.arange(data.shape[0])+1-hdr["CRPIX3"])*hdr["CD3_3"]
    band = np.min(np.abs(wave[:, None] - air), axis=1) <= 6.5
    finite = (np.isfinite(data[band]) & np.isfinite(variance[band]) & (variance[band]>0)).all(axis=0)
    muse = []
    for radius in (15.65, 17.65, 19.65):
        aperture = separation <= radius
        ok = aperture & finite
        fraction = ok.sum()/aperture.sum()
        assert fraction >= .99
        spectrum = np.sum(data[:, ok], axis=1, dtype=np.float64)
        sigma2 = np.sum(variance[:, ok], axis=1, dtype=np.float64)
        muse.append(dict(radiusArcsec=radius, pixels=int(ok.sum()), coverage=float(fraction),
                         **estimate(wave, spectrum, sigma2, air)))

with fits.open(lvm_file, memmap=True) as hdus:
    assert hdus[0].header["EXPOSURE"] == 15922
    slit = hdus["SLITMAP"].data
    index, = np.flatnonzero(slit["fiberid"] == 1658)
    lvm_center = SkyCoord(float(slit["ra"][index]), float(slit["dec"][index]), unit="deg")
    assert lvm_center.separation(center).arcsec < .01
    wave = hdus["WAVE"].data
    band = (wave >= 6532) & (wave <= 6599)
    flux = hdus["FLUX"].data[index, band].astype(float)
    ivar = hdus["IVAR"].data[index, band].astype(float)
    mask = hdus["MASK"].data[index, band]
    variance = np.full_like(ivar, np.nan)
    np.divide(1, ivar, out=variance, where=(ivar > 0) & (mask == 0))
    lvm = estimate(wave[band], flux, variance, vacuum)

print(json.dumps(dict(muse=muse, lvm=lvm, fiber=1658, lvmExposure=15922,
                      centerDeg=[center.ra.deg,center.dec.deg], relativeSpectralComparison=True,
                      spatialCovarianceIncluded=False, psfMatched=False, scientificClosure=False),
                 sort_keys=True))

