"""Verify geometric overlap of additional HLA ACS F660N visits with N11B."""
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

from astropy.coordinates import SkyCoord
from astropy.io.fits import getheader
from astropy import units as u


DISK = Path('O:/')
CENTER = (74.2,-66.405)
QUERY = 'https://hla.stsci.edu/cgi-bin/hlaSIAP.cgi?POS=74.2,-66.405&SIZE={}&inst=acs'
ARCHIVED = {'hst_9419_01_acs_wfc_f660n','hst_9419_02_acs_wfc_f660n'}
PINS = {'0.018': '6b58ff23adba13df0dab59ed481ba17fd78061a30e50cbd0e5ad9fbe8690efd5',
        '0.15': 'df968211394dead7d3014b116e196e9051e3a7c553fdd84034879102e0a51afe'}


def exact(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f'Input differs: {path.name}')
    return raw


def positions():
    leaf = DISK/'BKL046-N11B-spettroscopia-riferimento-20261203/t30-giraffe.fits'
    exact(leaf,'859eed2f05cd5725760cce59b277f366d45023fe5de3d952bd09420d44fac4a4')
    header = getheader(leaf,0)
    fiber = SkyCoord(header['RA']*u.deg,header['DEC']*u.deg)
    spatial = json.loads(exact(DISK/'BKL046-N11B-F660N-scala-spaziale-20261203/riscontro.json',
        '06acd30bf6c3add43db77f0099a5a98b7a8821a8fd18eb527792cdad06cde5cf'))
    grid = [row['offsetEastNorthArcsec'] for row in spatial['rows'] if row['data'] and not row['isMainScienceCenter']]
    if len(grid) != 87:
        raise ValueError('Frozen aperture roster differs')
    coords = [fiber.spherical_offsets_by(east*u.arcsec,north*u.arcsec) for east,north in grid]
    return [(v.ra.deg,v.dec.deg) for v in coords]


def inside(point, polygon):
    x,y = point
    cross = False
    first = polygon[-1]
    for next_point in polygon:
        x0,y0 = first
        x1,y1 = next_point
        if (y0>y) != (y1>y) and x < x0+(y-y0)*(x1-x0)/(y1-y0):
            cross = not cross
        first = next_point
    return cross


def edge_distance(point, polygon):
    """Approximate local sky distance in arcseconds near the small query."""
    weight = math.cos(math.radians(point[1]))
    projected = [((x-point[0])*weight,y-point[1]) for x,y in polygon]
    minimum = float('inf')
    for (x,y),(xx,yy) in zip(projected,[*projected[1:],projected[0]],strict=True):
        dx,dy = xx-x,yy-y
        scale = dx*dx+dy*dy
        along = min(1.,max(0.,-(x*dx+y*dy)/scale)) if scale else 0.
        minimum = min(minimum,math.hypot(x+along*dx,y+along*dy))
    return minimum*3600


def inventory(path,width,grid):
    root = ET.fromstring(exact(path,PINS[width]))
    status = root.findall('.//INFO')
    parameters = {entry.get('name'):entry.get('value') for entry in root.findall('.//PARAM')}
    if ([entry.get('value') for entry in status if entry.get('name') == 'QUERY_STATUS'] != ['OK']
            or float(parameters['INPUT:SIZE']) != float(width) or parameters['INPUT:inst'] != 'acs'
            or tuple(map(float,parameters['INPUT:POS'].split(','))) != CENTER):
        raise ValueError('Query response metadata differs')
    table, = root.findall('.//TABLE')
    columns = [field.attrib['name'] for field in table.findall('FIELD')]
    rows = [dict(zip(columns,(cell.text for cell in row),strict=True)) for row in table.findall('.//TR')]
    result = []
    for row in rows:
        if row['Detector'] != 'ACS/WFC' or row['Spectral_Elt'] != 'F660N' or row['Level'] not in ('2','3'):
            continue
        polygons = []
        for plane in re.split(r'Polygon\s+J2000\s+',row['regionSTCS'],flags=re.I)[1:]:
            coordinates = list(map(float,plane.split()))
            if len(coordinates) < 6 or len(coordinates) % 2:
                raise ValueError('Malformed footprint polygon')
            polygons.append(list(zip(coordinates[::2],coordinates[1::2],strict=True)))
        if not polygons:
            raise ValueError('Missing F660N footprint')
        covers = lambda point: any(inside(point,polygon) for polygon in polygons)
        center = covers(CENTER)
        hits = sum(covers(point) for point in grid)
        nearest = min(0. if covers(point) else min(edge_distance(point,polygon) for polygon in polygons)
                      for point in [CENTER,*grid])
        result.append({'dataset':row['Dataset'],'level':int(row['Level']),'proposal':row['PropID'],
            'visit':row['VisitNum'],'firstExposureUtc':row['StartTime'],'inputExposureCount':int(row['NExposures']),
            'centerInsideNominalFootprint':center,'gridCentersInsideNominalFootprint':hits,
            'nearestScienceOrGridCenterArcsec':nearest,
            'previouslyUsedVisit':row['Dataset'] in ARCHIVED})
    return {'sizeDegrees':float(width),'query':QUERY.format(width),'responseSha256':PINS[width],
            'returnedRows':len(rows),'f660n':sorted(result,key=lambda row:row['dataset'])}


def main(folder):
    grid = positions()
    narrow = inventory(folder/'hla-acs-0018.xml','0.018',grid)
    broad = inventory(folder/'hla-acs-015.xml','0.15',grid)
    direct = [row for row in broad['f660n'] if row['level'] == 2]
    if {r['dataset'] for r in direct if r['previouslyUsedVisit'] and r['centerInsideNominalFootprint']} != ARCHIVED:
        raise ValueError('Known controls are absent at the science center')
    extra = [row for row in direct if not row['previouslyUsedVisit']]
    print(json.dumps({'protocol':'BKL046_N11B_F660N_HLA_GEOMETRIC_VISIT_INVENTORY_V1','queries':[narrow,broad],
        'testedGridCenters':len(grid), 'additionalLevel2VisitsWithinOneArcsecOfAnyCenter':[
            row['dataset'] for row in extra if row['nearestScienceOrGridCenterArcsec']<=1.],
        'mastDirectQueryStatus':'POST_API_AND_TAP_TIMED_OUT', 'dqMaskCoverageVerified':False,
        'nativeExecutions':0,'scientificClosure':False},sort_keys=True,indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
