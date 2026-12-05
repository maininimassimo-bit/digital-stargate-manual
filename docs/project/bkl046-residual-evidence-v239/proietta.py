from csv import DictReader
from hashlib import sha256
from io import BytesIO, StringIO
import json
import math
from pathlib import Path
import sys

base=Path(__file__).parent
sys.path.insert(0,sys.argv[1])
import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS

def read_pinned(path, digest):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f'Input digest differs: {path}')
    return data

receipt=json.loads((base/'acquisizione.json').read_bytes())
policy=json.loads(read_pinned(base/'protocollo.json',receipt['protocolSha256']))
frames=json.loads(read_pinned(base/'impronte.json',policy['footprintSha256']))['exposures']
raw=read_pinned(base/'gaia-dr3.csv',receipt['responseSha256'])
rows=list(DictReader(StringIO(raw.decode('utf-8-sig'))))
if len(rows)!=receipt['rowCount'] or len({r['source_id'] for r in rows})!=len(rows):
    raise ValueError('Gaia catalog row count or uniqueness differs')

def finite(row, key):
    try:
        value=float(row[key])
    except (ValueError, TypeError):
        return None
    return value if math.isfinite(value) else None

source_root=Path('O:/BKL046-WFC3-fotometria-replica-v1')
results=[]
for frame in frames:
    target=SkyCoord(frame['raTarg']*u.deg,frame['decTarg']*u.deg)
    epoch=Time((frame['expStart']+frame['expEnd'])/2,format='mjd',scale='utc').jyear
    with fits.open(BytesIO(read_pinned(source_root/frame['file'],frame['pin'])),memmap=False) as hd:
        wcs=WCS(hd['SCI',1].header,hd)
        nx,ny=frame['shape']
        sources=[]
        for row in rows:
            pos=SkyCoord(float(row['ra'])*u.deg,float(row['dec'])*u.deg)
            pmra,pmdec,ref=(finite(row,key) for key in ('pmra','pmdec','ref_epoch'))
            motion=all(value is not None for value in (pmra,pmdec,ref))
            if motion:
                pos=pos.spherical_offsets_by(pmra*(epoch-ref)*u.mas,pmdec*(epoch-ref)*u.mas)
            sep=float(target.separation(pos).arcsec)
            x,y=map(float,wcs.world_to_pixel(pos))
            ruwe=finite(row,'ruwe')
            edge=policy['edgeGuardPixels']
            inner=edge<=x<=nx-1-edge and edge<=y<=ny-1-edge
            eligible=(inner and sep>=policy['targetExclusionArcsec'] and motion
                      and row['astrometric_params_solved'] in {str(i) for i in policy['allowedSolutionCodes']}
                      and ruwe is not None and ruwe<=policy['maxRUWE']
                      and row['duplicated_source'].lower() in ('0','false','f')
                      and all(finite(row,key) is not None for key in ('ra_error','dec_error')))
            sources.append(dict(id=row['source_id'],targetSeparationArcsec=sep,xy=[x,y],inside=0<=x<=nx-1 and 0<=y<=ny-1,insideGuard=inner,eligible=eligible))
        nearest=min(sources,key=lambda s:s['targetSeparationArcsec'])
        match=nearest['id'] if nearest['targetSeparationArcsec']<=policy['targetMatchArcsec'] else None
        eligible=[s for s in sources if s['eligible']]
        geometries=[np.array([[1,*s['xy']] for s in eligible if s is not omitted]) for omitted in eligible]
        enough=len(eligible)>=policy['minAffineAnchors'] and all(np.linalg.matrix_rank(a)==3 for a in geometries)
        results.append(dict(file=frame['file'],band=frame['band'],visit=frame['visit'],nearestGaia=nearest,targetMatched=match,interiorSources=[s for s in sources if s['inside']],eligibleIds=[s['id'] for s in eligible],affineLeaveOneOutGeometry=enough,translationCandidateGeometry=bool(eligible)))

report=dict(protocolSha256=receipt['protocolSha256'],catalogSha256=receipt['responseSha256'],catalogRows=len(rows),frames=results,framesWithAffineGeometry=sum(r['affineLeaveOneOutGeometry'] for r in results),framesWithTranslationGeometry=sum(r['translationCandidateGeometry'] for r in results),distinctTargetMatches=sorted(set(r['targetMatched'] for r in results if r['targetMatched'])),imageCentroidsMeasured=False,scientificClosures=0)
data=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
output=Path(sys.argv[2])
with output.open('xb') as handle:
    handle.write(data)
print(json.dumps({k:v for k,v in report.items() if k!='frames'}))
