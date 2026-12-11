"""Compare MUSE and LVM line ratios without a Gaussian line model."""

from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS


PINS = (
    '09937c86aa014aa123f3f2f8635be1db35215d2b776837336fc2c2aa41377971',
    'a71a37ee4f3d4738f419144c0feb9dd1acbebba57c058819f9ddab66f3b645f1',
    'a76b13b37427cd30b6b1a992d80c10a7d9c0a3ee4d2010b1954cd57c3300fe93',
)


def load_muse(path, center, lines):
    with fits.open(path, memmap=True) as hdus:
        hdu, stat = hdus['DATA'], hdus['STAT']
        hdr = hdu.header
        if hdus[0].header['ARCFILE'] != 'ADP.2016-07-19T06:16:41.288.fits' or hdr['CTYPE3'] != 'AWAV':
            raise ValueError('MUSE observation or wavelength convention differs')
        wave = hdr['CRVAL3'] + (np.arange(hdu.shape[0])+1-hdr['CRPIX3'])*hdr['CD3_3']
        y, x = np.indices(hdu.shape[1:])
        aperture = WCS(hdr).celestial.pixel_to_world(x, y).separation(center).arcsec <= 17.65
        band = (wave >= lines[0]-12) & (wave <= lines[2]+12)
        data, variance = hdu.data[band], stat.data[band]
        valid = aperture & np.all(np.isfinite(data) & np.isfinite(variance) & (variance > 0), axis=0)
        if valid.sum() < .99 * aperture.sum():
            raise ValueError('MUSE common spatial support below 99%')
        return (wave[band], data[:, valid].sum(axis=1, dtype=np.float64),
                variance[:, valid].sum(axis=1, dtype=np.float64), int(valid.sum()))


def load_lvm(path, center, lines):
    with fits.open(path, memmap=True) as hdus:
        slit = hdus['SLITMAP'].data
        index, = np.flatnonzero(slit['fiberid'] == 1658)
        actual = SkyCoord(float(slit['ra'][index]), float(slit['dec'][index]), unit='deg')
        if hdus[0].header['EXPOSURE'] != 15922 or actual.separation(center).arcsec >= .01:
            raise ValueError('LVM exposure or aperture differs')
        wave = hdus['WAVE'].data
        band = (wave >= lines[0]-12) & (wave <= lines[2]+12)
        y = hdus['FLUX'].data[index, band].astype(float)
        ivar = hdus['IVAR'].data[index, band].astype(float)
        valid = (hdus['MASK'].data[index, band] == 0) & np.isfinite(y) & np.isfinite(ivar) & (ivar > 0)
        return wave[band][valid].astype(float), y[valid], 1/ivar[valid], 1


def area(wave, flux, center, half_width):
    lo, hi = center-half_width, center+half_width
    inner = (wave > lo) & (wave < hi)
    samples = np.r_[lo, wave[inner], hi]
    nearby = wave[np.searchsorted(wave, lo)-1:np.searchsorted(wave, hi)+1]
    if not wave[0] < lo < hi < wave[-1] or inner.sum() < 4 or max(np.diff(nearby)) > 1.6:
        raise ValueError('Insufficient line samples or a missing spectral channel')
    return float(np.trapezoid(np.interp(samples, wave, flux), samples))


def ratios(wave, flux, variance, lines, degree, exclude, width, offset, weighted):
    side = (np.min(np.abs(wave[:, None]-lines), axis=1) > exclude)
    if side.sum() < 2*(degree+1) or not wave[side][0] < lines[0] < lines[2] < wave[side][-1]:
        raise ValueError('Continuum not supported on both sides')
    scale = np.max(np.abs(flux))
    x = (wave-lines[1])/30
    weights = (np.median(variance[side])/variance[side])**.5 if weighted else None
    coefs = np.polynomial.polynomial.polyfit(x[side], flux[side]/scale, degree, w=weights)
    continuum = np.polynomial.polynomial.polyval(x, coefs)*scale
    areas = [area(wave, flux-continuum, line+offset, width) for line in lines]
    if min(areas) <= 0:
        raise ValueError('At least one line has nonpositive integrated area')
    return {'nii6583ToHalpha':areas[2]/areas[1], 'nii6548ToHalpha':areas[0]/areas[1],
            'niiDoublet':areas[2]/areas[0], 'sideChannels':int(side.sum())}


def main(muse, lvm, prior):
    for path, digest in zip((muse, lvm, prior), PINS, strict=True):
        with path.open('rb') as stream:
            if file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError(f'Input fingerprint differs: {path.name}')
    baseline = json.loads(prior.read_bytes())
    center = SkyCoord(*baseline['centerDeg'], unit='deg')
    reference_muse, = [item for item in baseline['muse'] if item['radiusArcsec'] == 17.65]
    lines_muse = np.array([6548.05, 6562.80, 6583.45])+reference_muse['relativeShiftAngstrom']
    lines_lvm = np.array([6549.86, 6564.61, 6585.27])+baseline['lvm']['relativeShiftAngstrom']
    muse_wave, muse_flux, muse_var, muse_pixels = load_muse(muse,center,lines_muse)
    lvm_wave, lvm_flux, lvm_var, fibers = load_lvm(lvm,center,lines_lvm)
    results=[]
    for degree, exclude, width, shift, weighted in product((1,2,3),(5.5,6.5,7.5),(3.25,3.75,4.5,5.0),(-.5,0,.5),(False,True)):
        muse_row=ratios(muse_wave,muse_flux,muse_var,lines_muse,degree,exclude,width,shift,weighted)
        lvm_row=ratios(lvm_wave,lvm_flux,lvm_var,lines_lvm,degree,exclude,width,shift,weighted)
        results.append({'degree':degree,'excludeAngstrom':exclude,'halfWidthAngstrom':width,'shiftAngstrom':shift,
                        'varianceWeightedContinuum':weighted,'muse':muse_row,'lvm':lvm_row})
    key='nii6583ToHalpha'
    range_for=lambda instrument: [min(row[instrument][key] for row in results),max(row[instrument][key] for row in results)]
    paired=[row['muse'][key]-row['lvm'][key] for row in results]
    return {'fiber':1658,'musePixels':muse_pixels,'lvmFibers':fibers,'pairedCases':len(results),
            'museRange':range_for('muse'),'lvmRange':range_for('lvm'),'pairedGapRange':[min(paired),max(paired)],
            'unpairedMinimumGap':range_for('muse')[0]-range_for('lvm')[1],
            'gaussianLineFit':False,'covarianceMeasured':False,'scientificClosure':False,'cases':results}


if __name__ == '__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,allow_nan=False))
