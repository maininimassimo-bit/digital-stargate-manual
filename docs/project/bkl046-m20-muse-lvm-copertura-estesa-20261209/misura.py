"""Measure the same direct MUSE/LVM ratio in the first eligible aperture per cube."""

from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
import runpy
import sys

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS


AIR = np.array([6548.05, 6562.80, 6583.45])
VACUUM = np.array([6549.86, 6564.61, 6585.27])


def pin(path, expected):
    with path.open('rb') as stream:
        if file_digest(stream,'sha256').hexdigest() != expected:
            raise ValueError(f'Input fingerprint differs: {path.name}')


def centroid(wave, flux, approximate):
    distance=wave-approximate
    side=(abs(distance)>=5.5)&(abs(distance)<=7)
    line=abs(distance)<=3.5
    if side.sum()<2 or line.sum()<4:
        raise ValueError('Insufficient samples for H-alpha centroid')
    fit=np.polynomial.polynomial.polyfit(distance[side],flux[side],1)
    excess=np.maximum(flux[line]-np.polynomial.polynomial.polyval(distance[line],fit),0)
    if not excess.sum()>0:
        raise ValueError('No positive H-alpha line')
    return float(np.average(wave[line],weights=excess))


def muse_data(file, identifier, center):
    with fits.open(file,memmap=True) as hdus:
        data,stat=hdus['DATA'],hdus['STAT']
        hdr=data.header
        if hdus[0].header['ARCFILE'] != identifier+'.fits' or hdr['CUNIT3'].lower()!='angstrom':
            raise ValueError('Unexpected ESO cube metadata')
        lines,expected={'AWAV':(AIR,0.),'WAVE':(VACUUM,0.)}[hdr['CTYPE3']]
        step=hdr.get('CD3_3',hdr.get('CDELT3'))
        if step is None or step<=0:
            raise ValueError('Unexpected spectral direction')
        wave=hdr['CRVAL3']+(np.arange(data.shape[0])+1-hdr['CRPIX3'])*step
        y,x=np.indices(data.shape[1:])
        aperture=WCS(hdr).celestial.pixel_to_world(x,y).separation(center).arcsec<=17.65
        band=(wave>=lines[0]-12)&(wave<=lines[2]+12)
        data,stat=data.data[band],stat.data[band]
        usable=aperture & np.all(np.isfinite(data)&np.isfinite(stat)&(stat>0),axis=0)
        # Also compare to the area expected from the WCS so clipped cubes cannot
        # look complete merely because aperture pixels outside the array are absent.
        from astropy.wcs.utils import proj_plane_pixel_area
        expected_pixels=np.pi*17.65**2/(proj_plane_pixel_area(WCS(hdr).celestial)*3600**2)
        fraction=float(usable.sum()/expected_pixels)
        if fraction<.99 or fraction>1.01 or usable.sum()<.99*aperture.sum():
            raise ValueError(f'MUSE aperture coverage inadequate: {fraction:.5f}')
        flux=data[:,usable].sum(axis=1,dtype=np.float64)
        variance=stat[:,usable].sum(axis=1,dtype=np.float64)
        return (wave[band],flux,variance,lines,expected),fraction,int(usable.sum())


def lvm_data(hdus, index):
    wave=hdus['WAVE'].data
    band=(wave>=VACUUM[0]-14.5)&(wave<=VACUUM[2]+9.5)
    flux=hdus['FLUX'].data[index,band].astype(float)
    ivar=hdus['IVAR'].data[index,band].astype(float)
    valid=(hdus['MASK'].data[index,band]==0)&np.isfinite(flux)&np.isfinite(ivar)&(ivar>0)
    return wave[band][valid].astype(float),flux[valid],1/ivar[valid],VACUUM,-2.45


def measure(data, integrate):
    wave,flux,variance,lines,initial_shift=data
    shift=centroid(wave,flux,lines[1]+initial_shift)-lines[1]
    realigned=lines+shift
    nominal=integrate(wave,flux,variance,realigned,1,6.5,4.5,0,False)
    trials=[integrate(wave,flux,variance,realigned,d,6.5,w,o,False)['nii6583ToHalpha']
            for d,w,o in product((1,2),(3.75,4.5,5.),(-.5,0.,.5))]
    return dict(nominal,centroidHalphaAngstrom=float(realigned[1]),sensitivityRange=[min(trials),max(trials)])


def main(cutouts, lvm, previous, control):
    pin(lvm,'a71a37ee4f3d4738f419144c0feb9dd1acbebba57c058819f9ddab66f3b645f1')
    pin(previous,'66875d9af3b86e7b0bd39c787ab2e83a43db51669fb990496cc293b3be12ba1c')
    integrate=runpy.run_path(str(previous))['ratios']
    acquisition=json.loads((cutouts/'acquisizione.json').read_bytes())
    retry_dir=cutouts/'secondo-tentativo'
    retry={(row['cube'],row['fiber']):row for row in json.loads((retry_dir/'acquisizione.json').read_bytes())}
    sources=[]
    for row in acquisition:
        key=(row['cube'],row['fiber'])
        if row['usable'] or key not in retry:
            sources.append((cutouts/row['file'],row))
        else:
            replacement=retry[key]
            if row['url']!=replacement['url']:
                raise ValueError('Retry does not match the fixed aperture request')
            sources.append((retry_dir/replacement['file'],replacement))
    sources.append((control,{'cube':'ADP.2016-07-19T06:16:41.288','fiber':1658,'usable':True,
                            'sha256':'09937c86aa014aa123f3f2f8635be1db35215d2b776837336fc2c2aa41377971'}))
    measured=[]
    with fits.open(lvm,memmap=True) as hdus:
        slit=hdus['SLITMAP'].data
        if hdus[0].header['EXPOSURE']!=15922:
            raise ValueError('Unexpected exposure')
        for file,row in sources:
            result={'fiber':row['fiber'],'cube':row['cube']}
            if not row['usable']:
                measured.append(dict(result,measured=False,reason='Cutout not verified'))
                continue
            pin(file,row['sha256'])
            index,=np.flatnonzero(slit['fiberid']==row['fiber'])
            center=SkyCoord(float(slit['ra'][index]),float(slit['dec'][index]),unit='deg')
            try:
                muse,coverage,pixels=muse_data(file,row['cube'],center)
                m,l=measure(muse,integrate),measure(lvm_data(hdus,index),integrate)
            except (ValueError,KeyError) as error:
                measured.append(dict(result,measured=False,reason=str(error)))
                continue
            gap=m['nii6583ToHalpha']-l['nii6583ToHalpha']
            measured.append(dict(result,measured=True,muse=m,lvm=l,coverage=coverage,musePixels=pixels,
                                 nominalGap=gap, minimumGap=m['sensitivityRange'][0]-l['sensitivityRange'][1],
                                 maximumGap=m['sensitivityRange'][1]-l['sensitivityRange'][0]))
    control_row=measured.pop()
    return {'availableNewCutouts':sum(row['usable'] for _,row in sources[:-1]),'control':control_row,
            'measuredNewApertures':sum(row['measured'] for row in measured),'apertures':measured,
            'uniformSamplingAcrossField':False,'scientificClosure':False}


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,allow_nan=False))
