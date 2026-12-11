"""Test a common cross-calibration and inter-epoch overlap using pinned records."""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

import numpy as np


def read(path, pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f'Input fingerprint differs: {path.name}')
    return raw


def project(coords):
    ra,dec=np.deg2rad(np.array(coords,dtype=float).reshape(-1,2).T)
    ra0,dec0=np.deg2rad((270.675,-22.9716666667))
    d=ra-ra0
    divisor=np.sin(dec0)*np.sin(dec)+np.cos(dec0)*np.cos(dec)*np.cos(d)
    if np.min(divisor)<=0:
        raise ValueError('Footprint outside the projection hemisphere')
    x=np.cos(dec)*np.sin(d)/divisor
    y=(np.cos(dec0)*np.sin(dec)-np.sin(dec0)*np.cos(dec)*np.cos(d))/divisor
    result=np.column_stack((x,y))*180*3600/np.pi
    cross=det(result,np.roll(result,-1,axis=0)).sum()
    return result if cross>0 else result[::-1]


def det(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]


def intersection(poly, clip):
    for start,end in zip(clip,np.roll(clip,-1,axis=0),strict=True):
        if not len(poly):
            break
        points=[]
        for u,v in zip(poly,np.roll(poly,-1,axis=0),strict=True):
            x,y=det(end-start,u-start),det(end-start,v-start)
            if x>=0:
                points.append(u)
            if (x>=0)!=(y>=0):
                points.append(u+(v-u)*x/(x-y))
        poly=np.asarray(points)
    return poly


def gap(a,b):
    def distances(points, polygon):
        start=polygon
        delta=np.roll(polygon,-1,axis=0)-start
        ray=points[:,None,:]-start
        frac=np.clip(np.sum(ray*delta,axis=2)/np.sum(delta**2,axis=1),0,1)
        return float(np.linalg.norm(ray-frac[:,:,None]*delta,axis=2).min())
    return min(distances(a,b),distances(b,a))


def footprint_pairs(xml):
    tree=ET.fromstring(xml)
    fields=[n.attrib['name'].lower() for n in tree.findall('.//{*}FIELD')]
    epochs={'2016':{},'2023':{}}
    for row in tree.findall('.//{*}TR'):
        item=dict(zip(fields,(n.text for n in row),strict=True))
        name=item['obs_publisher_did'].split('?')[-1]
        frame,equinox,*coords=item['s_region'].split()
        if (frame,equinox)!=('POLYGON','J2000'):
            raise ValueError('Unexpected polygon frame')
        polygon=project(coords)
        if (det(np.roll(polygon,-1,axis=0)-polygon,np.roll(polygon,-2,axis=0)-polygon)<-1e-8).any():
            raise ValueError('Nonconvex footprint')
        epochs[name[4:8]][name]=polygon
    result=[]
    for (a,poly),(b,clip) in product(epochs['2016'].items(),epochs['2023'].items()):
        overlap=intersection(poly,clip)
        area=float(abs(det(overlap,np.roll(overlap,-1,axis=0)).sum())/2) if len(overlap)>=3 else 0.
        result.append({'cube2016':a,'cube2023':b,'overlapArcsec2Projected':area,
                       'gapArcsecProjected':0. if len(overlap) else gap(poly,clip)})
    if len(epochs['2016'])+len(epochs['2023'])!=15:
        raise ValueError('Unexpected footprint count')
    # Test the clipping routine with identical and deliberately disjoint polygons.
    example=np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])
    assert len(intersection(example,example))==4 and not len(intersection(example,example+2))
    return result


def scale_test(rows):
    intervals=[]
    for row in rows:
        m0,m1=row['muse']['sensitivityRange']
        l0,l1=row['lvm']['sensitivityRange']
        if not(0<m0<=m1 and 0<l0<=l1):
            raise ValueError('Unexpected ratio interval')
        intervals.append({'fiber':row['fiber'],'factor':[l0/m1,l1/m0],
                          'additiveCorrection':[l0-m1,l1-m0]})

    def combine(group,key):
        lower=max(row[key][0] for row in group)
        upper=min(row[key][1] for row in group)
        return {'lower':lower,'upper':upper,'nonempty':lower<=upper}

    factor=combine(intervals,'factor')
    additive=combine(intervals,'additiveCorrection')
    denominator=factor['lower']+factor['upper']
    bound=max(0.,(factor['lower']-factor['upper'])/denominator)
    return {'intervals':intervals,'commonFactor':factor,'commonAdditiveCorrection':additive,
            'optimisticMinimaxRelativeResidual':bound,
            'leaveOneOutAllDisjoint':all(not combine([item for item in intervals if item!=left],'factor')['nonempty']
                                         for left in intervals)}


def main(xml,measurements):
    polygons=footprint_pairs(read(xml,'4a3408d6fb2e5c17253df8b09d3c5b2f353acf5af2c9bb2825b2d65b3200d64c'))
    findings=json.loads(read(measurements,'ccfa29b68c4be7eee12c5fc4a1b1b442d98a0a357a1c4ae7b7e6e347284196f4'))
    rows=[*findings['apertures'],findings['control']]
    if len(rows)!=7 or not all(row['measured'] for row in rows):
        raise ValueError('Unexpected matched apertures')
    return {'footprints':polygons,'interEpochPairs':len(polygons),
            'positiveInterEpochOverlaps':sum(row['overlapArcsec2Projected']>1e-6 for row in polygons),
            'closestInterEpochPair':min(polygons,key=lambda row:row['gapArcsecProjected']),
            'calibration':scale_test(rows),'scope':'Nominal footprints and seven local sensitivity intervals, not a population test.',
            'scientificClosure':False}


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,allow_nan=False))
