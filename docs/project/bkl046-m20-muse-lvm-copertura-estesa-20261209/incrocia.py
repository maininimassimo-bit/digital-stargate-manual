"""Locate full LVM science apertures in the previously archived MUSE footprints."""

from hashlib import file_digest
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits


PINS = ('a71a37ee4f3d4738f419144c0feb9dd1acbebba57c058819f9ddab66f3b645f1',
        '4a3408d6fb2e5c17253df8b09d3c5b2f353acf5af2c9bb2825b2d65b3200d64c')
ARCSEC = 180 * 3600 / np.pi
RADIUS = 17.65


def xyz(ra, dec):
    return SkyCoord(ra, dec, unit='deg').cartesian.xyz.value.T


def main(lvm, xml):
    for path, digest in zip((lvm, xml), PINS, strict=True):
        with path.open('rb') as stream:
            if file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError(f'Input fingerprint differs: {path.name}')
    with fits.open(lvm, memmap=True) as hdus:
        if hdus[0].header['EXPOSURE'] != 15922:
            raise ValueError('Unexpected exposure')
        slit = hdus['SLITMAP'].data
        wave = hdus['WAVE'].data
        band = (wave >= 6541) & (wave <= 6592)
        flux, ivar, mask = (hdus[name].data[:, band] for name in ('FLUX', 'IVAR', 'MASK'))
        valid = (mask == 0) & np.isfinite(flux) & np.isfinite(ivar) & (ivar > 0)
        science = (slit['telescope']=='Sci') & (slit['targettype']=='science') & (slit['fibstatus']==0)
        science &= np.isfinite(slit['ra']) & np.isfinite(slit['dec'])
        selected = np.flatnonzero(science & (valid.sum(axis=1) >= .9 * band.sum()))
        ids = slit['fiberid'][selected].copy()
        ra, dec = (slit[field][selected].astype(float) for field in ('ra','dec'))
    centers = xyz(ra,dec)
    tree = ET.parse(xml)
    if [node.attrib.get('value') for node in tree.findall('.//{*}INFO')
            if node.attrib.get('name')=='QUERY_STATUS'] != ['OK']:
        raise ValueError('Incomplete ESO result')
    fields = [field.attrib['name'].lower() for field in tree.findall('.//{*}FIELD')]
    rows=[]
    union=set()
    for row in tree.findall('.//{*}TR'):
        item=dict(zip(fields,(cell.text for cell in row),strict=True))
        frame,equinox,*coordinates=item['s_region'].split()
        if (frame,equinox)!=('POLYGON','J2000'):
            raise ValueError('Unexpected footprint frame')
        polygon=xyz(*np.asarray(coordinates,dtype=float).reshape(-1,2).T)
        edge=np.cross(polygon,np.roll(polygon,-1,axis=0))
        edge/=np.linalg.norm(edge,axis=1)[:,None]
        edge*=np.sign(edge@polygon.mean(axis=0))[:,None]
        if np.min(polygon@edge.T)<-1e-10:
            raise ValueError('Nonconvex footprint')
        margin=np.arcsin(np.clip(centers@edge.T,-1,1)).min(axis=1)*ARCSEC-RADIUS
        full=np.flatnonzero(margin>=0)
        contained=[{'fiber':int(ids[index]),'ra':ra[index],'dec':dec[index],
                    'clearanceArcsec':float(margin[index])} for index in full]
        union.update(item['fiber'] for item in contained)
        rows.append({'cube':item['obs_publisher_did'].split('?')[-1],'mjd':float(item['t_min']),
                     'fullyContained':contained,'possibleOverlapCount':int((margin>=-2*RADIUS).sum())})
    if len(rows)!=15 or 1658 not in union:
        raise ValueError('Archived aperture not recovered')
    return {'lvmExposure':15922,'eligibleScienceFibers':len(ids),'fullyContainedUniqueFibers':sorted(union),
            'apertureRadiusArcsec':RADIUS,'museFootprints':rows,'pixelCoverageMeasured':False,'scientificClosure':False}


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,allow_nan=False))
