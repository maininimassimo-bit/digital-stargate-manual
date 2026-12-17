from csv import DictReader
from hashlib import file_digest,sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import sys
from zipfile import ZipFile

base=Path(__file__).parent
joint=Path('O:/BKL046-WFC3-P330E-F300X-congiunto-v1')
wide=Path('O:/BKL046-WFC3-P330E-riferimenti-MAST-v1')
geometry=Path('O:/BKL046-WFC3-P330E-ancore-Gaia-v1')
sub=Path('O:/BKL046-WFC3-fotometria-replica-v1')
raw=(base/'protocollo.json').read_bytes()
policy_hash=sha256(raw).hexdigest()
assert policy_hash=='e156c7308d63b3c1fc874da219e1f90dabe70b1cc7f9213ed06d8d603ee2879a'
p=json.loads(raw)
sys.path.insert(0,sys.argv[1])
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS
import numpy as np

def h(raw):
    return sha256(raw).hexdigest()

data=(joint/(joint.name+'.zip')).read_bytes()
assert h(data)==p['jointSha256']
with ZipFile(BytesIO(data)) as z:
    result=json.loads(z.read('sensibilita.json'))
    accepted=[r for r in result['records'] if r['accepted'] and r['displacement']==[0,0]]
assert len(accepted)==3 and result['postHocSensitivity']
catalog=(wide/'gaia-campo-largo.tsv').read_bytes()
assert h(catalog)==p['catalogSha256']
lines=[x for x in catalog.decode('utf-8-sig').splitlines() if x and not x.startswith('#')]
starlist={row['Source'].strip():row for row in DictReader([lines[0],*lines[3:]],delimiter='\t')}
geometry_policy=(geometry/'protocollo.json').read_bytes()
assert h(geometry_policy)==p['geometryPolicySha256']
footprints=(geometry/'impronte.json').read_bytes()
assert h(footprints)==json.loads(geometry_policy)['footprintSha256']
subarrays=json.loads(footprints)['exposures']
assert len(subarrays)==8

def pinned_fits(path,pin):
    with path.open('rb') as f:
        assert file_digest(f,'sha256').hexdigest()==pin
    return fits.open(path,memmap=True)

def at_epoch(identity,epoch):
    star=starlist[identity]
    sky=SkyCoord(float(star['RA_ICRS'])*u.deg,float(star['DE_ICRS'])*u.deg)
    return sky.spherical_offsets_by(float(star['pmRA'])*(epoch-2016)*u.mas,float(star['pmDE'])*(epoch-2016)*u.mas)

def solutions(hd,chip,sky):
    sci,=[e for e in hd[1:] if e.name=='SCI' and e.header['CCDCHIP']==chip]
    version=sci.header['EXTVER']
    nx,ny=sci.header['NAXIS1'],sci.header['NAXIS2']
    projections=[]
    def project(w,meta,origin,image_sha=None,wrapper=None):
        w=w.celestial
        xy=np.asarray(w.world_to_pixel(sky),dtype=float).T
        rsky=w.pixel_to_world(xy[:,0],xy[:,1])
        check=np.asarray(w.world_to_pixel(rsky),dtype=float).T
        error=float(np.max(np.linalg.norm(check-xy,axis=1)))
        assert error<=p['roundTripMaxPx'] and np.isfinite(xy).all()
        inside=np.all((xy>=0)&(xy<=np.asarray([nx-1,ny-1])),axis=1)
        projections.append(dict(origin=origin,headerletSha256=image_sha,wcs=meta.get('WCSNAME') or wrapper,
                                hdrName=meta.get('HDRNAME'),fitMethod=meta.get('FITMETH'),
                                nMatches=meta.get('NMATCH',meta.get('NMATCHES')),xy=xy.tolist(),
                                inside=inside.tolist(),roundTripMaxPx=error))
    project(WCS(sci.header,hd),sci.header,'SCI')
    for ext in (e for e in hd if e.name=='HDRLET'):
        payload=ext.data.tobytes()
        with fits.open(BytesIO(payload),memmap=False) as saved:
            nodes=[e for e in saved if e.name=='SIPWCS' and e.header['TG_ENAME']=='SCI' and e.header['TG_EVER']==version]
            if len(nodes)!=1:
                raise ValueError(f'Expected one headerlet solution for SCI,{version}')
            project(WCS(nodes[0].header,saved),saved[0].header,'HDRLET',h(payload),ext.header.get('WCSNAME'))
    return projections

def midpoint(hd):
    key=hd[0].header
    return Time((key['EXPSTART']+key['EXPEND'])/2,format='mjd',scale='utc').jyear

name=p['f300xReference']
with pinned_fits(wide/(name+'_flc.fits'),result['fits'][name]) as hd:
    sky=SkyCoord([at_epoch(r['source'],midpoint(hd)) for r in accepted])
    f300x=solutions(hd,p['f300xChip'],sky)
expected=np.asarray([r['referenceXY'] for r in accepted])
assert np.allclose(expected,np.asarray(f300x[0]['xy']),rtol=0,atol=1e-7)
positions={key:expected+np.asarray([r[field] for r in accepted]) for key,field in [('fit','fitOffset'),('heldOut','independentPeakOffset')]}
for entry in f300x:
    residual={}
    for key,observed in positions.items():
        delta=observed-np.asarray(entry['xy'])
        residual[key]=dict(offsetsPx=delta.tolist(),magnitudesPx=np.linalg.norm(delta,axis=1).tolist(),medianPx=float(np.median(np.linalg.norm(delta,axis=1))))
    entry['residual']=residual

small=[]
for row in subarrays:
    with pinned_fits(sub/row['file'],row['pin']) as hd:
        key=hd[0].header
        sky=SkyCoord([at_epoch(p['p330eTargetId'],midpoint(hd))])
        options=solutions(hd,p['p330eChip'],sky)
        separation=max(float(np.linalg.norm(np.asarray(a['xy'])-np.asarray(b['xy']))) for a,b in combinations(options,2))
        small.append(dict(id=row['file'],band=row['band'],visit=row['visit'],rollDeg=key['PA_V3'],
                          maxSolutionSeparationPx=separation,solutions=options))
report=dict(schema='BKL046_P330E_HEADERLET_DIAGNOSTIC_RESULT_V1',protocolSha256=policy_hash,
            reference=name,exploratorySourceIds=[r['source'] for r in accepted],f300x=f300x,
            subarrays=small,subarraySolutionSeparationRangePx=[fn(s['maxSolutionSeparationPx'] for s in small) for fn in (min,max)],
            crossVisitTransferEstablished=False,scientificClosures=0)
with Path(sys.argv[2]).open('xb') as f:
    f.write((json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps({k:v for k,v in report.items() if k not in ('f300x','subarrays')}))
for e in f300x:
    print(e['origin'],e['wcs'],e['fitMethod'],e['nMatches'],e['residual']['fit']['medianPx'],e['residual']['heldOut']['medianPx'])
for r in small:
    print(r['id'],r['maxSolutionSeparationPx'])
