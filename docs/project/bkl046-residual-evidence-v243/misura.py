from csv import DictReader
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys

base=Path(__file__).parent
prior=Path('O:/BKL046-WFC3-P330E-riferimenti-MAST-v1')
policy_bytes=(base/'protocollo-misura.json').read_bytes()
digest=sha256(policy_bytes).hexdigest()
assert digest=='2ab9c50ed13cc5da2e67115e16e4b5dbce39a4d2aad22a5564ec8141759bdf47'
p=json.loads(policy_bytes)
sys.path.insert(0,sys.argv[1])
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS
import numpy as np

catalog=(prior/'gaia-campo-largo.tsv').read_bytes()
assert sha256(catalog).hexdigest()=='542daa133467766223e5f04bd2e8d0ec19edd9615098dd3d41c1905f3418ee97'
lines=[x for x in catalog.decode('utf-8-sig').splitlines() if x and not x.startswith('#')]
star,=[x for x in DictReader([lines[0],*lines[3:]],delimiter='\t') if x['Source'].strip()==p['star']]
pos=SkyCoord(float(star['RA_ICRS'])*u.deg,float(star['DE_ICRS'])*u.deg)
target=SkyCoord(247.8908140356*u.deg,30.14595286461*u.deg)

def measure(sci,err,dq,x,y):
    pad=p['detectorSearchPx']+max(p['annulusPx'])+1
    xi,yi=round(x),round(y)
    y0,y1,x0,x1=yi-pad,yi+pad+1,xi-pad,xi+pad+1
    if min(x0,y0)<0 or y1>sci.shape[0] or x1>sci.shape[1]:
        return dict(status='EDGE')
    ss=sci[y0:y1,x0:x1].astype(float)
    ee=err[y0:y1,x0:x1].astype(float)
    valid=(dq[y0:y1,x0:x1]==0)&np.isfinite(ss)&np.isfinite(ee)&(ee>0)
    yy,xx=np.mgrid[y0:y1,x0:x1]
    search=valid&(np.hypot(xx-x,yy-y)<=p['detectorSearchPx'])
    if not np.any(search):
        return dict(status='DQ_NO_VALID_SEARCH')
    ix=np.unravel_index(np.argmax(np.where(search,ss,-np.inf)),ss.shape)
    xp,yp=xx[ix],yy[ix]
    d=np.hypot(xx-xp,yy-yp)
    ap=d<=p['fitRadiusPx']
    sky=valid & (d>=p['annulusPx'][0]) & (d<=p['annulusPx'][1])
    if not np.all(valid[ap]) or np.count_nonzero(sky)<20:
        return dict(status='DQ_INCOMPLETE',peak=[int(xp),int(yp)])
    signal=ss-np.median(ss[sky])
    weighted=np.maximum(signal[ap],0)
    snr=float(np.sum(signal[ap])/np.hypot.reduce(ee[ap]))
    if snr<p['minSnr'] or signal[ix]<=0:
        return dict(status='LOW_SNR',snr=snr)
    if np.any(search & (d>=3) & (signal>signal[ix]*p['maxShapePeakRatio'])):
        return dict(status='AMBIGUOUS',snr=snr)
    centroid=np.array([np.average(xx[ap],weights=weighted),np.average(yy[ap],weights=weighted)])
    offset=centroid-np.array([x,y])
    if max(np.hypot(*offset),np.hypot(xp-x,yp-y))>=p['detectorSearchPx']-1:
        return dict(status='PEAK_AT_EDGE',snr=snr)
    return dict(status='MEASURED',snr=snr,xy=centroid.tolist(),offset=offset.tolist())

reports=[]
for row in p['candidates']:
    path=base/(row['id']+'_flc.fits')
    assert path.stat().st_size==row['bytes']
    with path.open('rb') as handle:
        assert file_digest(handle,'md5').hexdigest()==row['md5']
    with path.open('rb') as handle:
        image_hash=file_digest(handle,'sha256').hexdigest()
    with fits.open(path,memmap=True) as hd:
        key=hd[0].header
        assert key['ROOTNAME'].strip()==row['id'] and key['PROPOSID']==13573 and key['FILTER']==row['band']
        epoch=Time((key['EXPSTART']+key['EXPEND'])/2,format='mjd',scale='utc').jyear
        coord=pos.spherical_offsets_by(float(star['pmRA'])*(epoch-2016)*u.mas,float(star['pmDE'])*(epoch-2016)*u.mas)
        for h in hd[1:]:
            if h.name!='SCI':
                continue
            w=WCS(h.header,hd)
            x,y=map(float,w.world_to_pixel(coord))
            nx,ny=h.header['NAXIS1'],h.header['NAXIS2']
            if not (0<=x<nx and 0<=y<ny):
                continue
            xt,yt=map(float,w.world_to_pixel(target))
            v=h.header['EXTVER']
            planes=h.data,hd['ERR',v].data,hd['DQ',v].data
            m=measure(*planes,x,y)
            controls=[measure(*planes,x+dx,y+dy) for dx,dy in p['controlOffsets']]
            if m['status']=='MEASURED':
                a,b=coord.spherical_offsets_to(w.pixel_to_world(*m['xy']))
                m['skyOffsetArcsec']=[a.arcsec,b.arcsec]
            reports.append(dict(id=row['id'],band=row['band'],sha256=image_hash,chip=h.header['CCDCHIP'],shape=[nx,ny],wcs=h.header['WCSNAME'],targetInFrame=0<=xt<nx and 0<=yt<ny,expectedXY=[x,y],measurement=m,controls=controls))
assert len(reports)==2
value=dict(schema='BKL046_P330E_CROSS_VISIT_SINGLE_ANCHOR_RESULT_V1',protocolSha256=digest,star=p['star'],resolvedBands=[r['band'] for r in reports if r['measurement']['status']=='MEASURED'],measuredControls=sum(x['status']=='MEASURED' for r in reports for x in r['controls']),reports=reports,independentCommonStars=1,transferQualified=False,scientificClosures=0)
with Path(sys.argv[2]).open('xb') as handle:
    handle.write((json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps(value))
