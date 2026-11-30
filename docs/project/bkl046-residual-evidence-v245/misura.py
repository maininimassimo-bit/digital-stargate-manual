from csv import DictReader
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

base=Path(__file__).parent
joint=Path('O:/BKL046-WFC3-P330E-F300X-congiunto-v1')
first=Path('O:/BKL046-WFC3-P330E-riferimenti-MAST-v1')
remaining=Path('O:/BKL046-WFC3-P330E-riferimenti-F300X-replica-v1')
praw=(base/'protocollo.json').read_bytes()
digest=sha256(praw).hexdigest()
assert digest=='0ba3494a43244e8fb58dce36e8dbf6bbb52bf29541b1f312fa43aefd38d7da6b'
p=json.loads(praw)
sys.path.insert(0,sys.argv[1])
from astropy.coordinates import SkyCoord
from astropy import units as u
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS
import numpy as np

raw=(joint/(joint.name+'.zip')).read_bytes()
assert sha256(raw).hexdigest()==p['inputSha256']
with ZipFile(BytesIO(raw)) as z:
    report=json.loads(z.read('sensibilita.json'))
    assert report['postHocSensitivity'] and report['acceptedOffsetControls']==0
    anchors=[a for a in report['records'] if a['accepted'] and a['displacement']==[0,0]]
assert len(anchors)==3
training=np.array([a['fitOffset'] for a in anchors])
check=np.array([a['independentPeakOffset'] for a in anchors])
folds=[]
for i,a in enumerate(anchors):
    learn=np.arange(3)!=i
    forward=np.mean(training[learn],axis=0)
    reverse=np.mean(check[learn],axis=0)
    folds.append(dict(source=a['source'],forwardPx=float(np.linalg.norm(check[i]-forward)),
                      reversePx=float(np.linalg.norm(training[i]-reverse))))
assert len(folds)==3

gaia=(first/'gaia-campo-largo.tsv').read_bytes()
assert sha256(gaia).hexdigest()=='542daa133467766223e5f04bd2e8d0ec19edd9615098dd3d41c1905f3418ee97'
tsv=[line for line in gaia.decode('utf-8-sig').splitlines() if line and not line.startswith('#')]
target,=[r for r in DictReader([tsv[0],*tsv[3:]],delimiter='\t') if r['Source'].strip()==p['starId']]

def open_verified(name):
    directory=first if name=='ie6y54a4q' else remaining
    path=directory/(name+'_flc.fits')
    with path.open('rb') as f:
        assert file_digest(f,'sha256').hexdigest()==report['fits'][name]
    return fits.open(path,memmap=True)

with open_verified('ie6y54a4q') as hd:
    w=WCS(hd['SCI',1].header,hd)
    expected=np.array([a['referenceXY'] for a in anchors])
    measured=expected+training
    ca=w.pixel_to_world(expected[:,0],expected[:,1])
    cb=w.pixel_to_world(measured[:,0],measured[:,1])
    east,north=ca.spherical_offsets_to(cb)
    shift=np.array([np.mean(east.arcsec),np.mean(north.arcsec)])

def interpolate(sci,err,dq,xy):
    lo=np.floor(xy).astype(int)
    dx,dy=np.moveaxis(xy-lo,-1,0)
    x,y=np.moveaxis(lo,-1,0)
    assert np.min(x)>=0 and np.min(y)>=0 and np.max(x)+1<sci.shape[1] and np.max(y)+1<sci.shape[0]
    xi=np.stack([x,x+1,x,x+1],axis=-1)
    yi=np.stack([y,y,y+1,y+1],axis=-1)
    weight=np.stack([(1-dx)*(1-dy),dx*(1-dy),(1-dx)*dy,dx*dy],axis=-1)
    science=sci[yi,xi]
    sigma=err[yi,xi]
    good=np.all((dq[yi,xi]==0)&np.isfinite(science)&np.isfinite(sigma)&(sigma>0),axis=-1)
    return np.sum(weight*science,axis=-1),np.sum((weight*sigma)**2,axis=-1),good

def symmetry(sci,err,dq,center,inner,outer):
    n=p['targetGridRadiusPx']
    d=p['targetGridStepPx']
    dr=np.arange(-n,n+d,d)
    grid=np.array([(x,y) for y in dr for x in dr])
    # One sample per mirrored pair. Use the same offsets at every trial center.
    side=range(-outer,outer+1)
    offsets=np.array([(x,y) for y in side for x in side if (y>0 or (y==0 and x>0)) and inner*inner<x*x+y*y<=outer*outer])
    centers=center+grid[:,None,:]
    a,var_a,qa=interpolate(sci,err,dq,centers+offsets)
    b,var_b,qb=interpolate(sci,err,dq,centers-offsets)
    common=np.all(qa&qb,axis=0)
    if np.count_nonzero(common)<p['targetMinSymmetryPairs']:
        return dict(status='INSUFFICIENT_COMMON_DQ',commonPairs=int(np.count_nonzero(common)))
    loss=np.mean((a[:,common]-b[:,common])**2/(var_a[:,common]+var_b[:,common]),axis=1)
    best=np.argmin(loss)
    boundary=bool(max(abs(grid[best]))==n)
    return dict(status='BOUNDARY' if boundary else 'INTERIOR',residualPx=grid[best].tolist(),commonPairs=int(np.count_nonzero(common)),
                bestScore=float(loss[best]),nominalScore=float(loss[np.where(np.all(grid==0,axis=1))[0][0]]))

results=[]
for identity in report['heldOut']:
    with open_verified(identity) as hd:
        hdr=hd[0].header
        sci,err,dq=(hd[name,1].data for name in ('SCI','ERR','DQ'))
        assert hd['SCI',1].header['CCDCHIP']==2
        w=WCS(hd['SCI',1].header,hd)
        epoch=Time((hdr['EXPSTART']+hdr['EXPEND'])/2,format='mjd',scale='utc').jyear
        g=SkyCoord(float(target['RA_ICRS'])*u.deg,float(target['DE_ICRS'])*u.deg)
        g=g.spherical_offsets_by(float(target['pmRA'])*(epoch-2016)*u.mas,float(target['pmDE'])*(epoch-2016)*u.mas)
        uncorrected=np.asarray(w.world_to_pixel(g))
        pred=np.asarray(w.world_to_pixel(g.spherical_offsets_by(shift[0]*u.arcsec,shift[1]*u.arcsec)))
        outcomes=[dict(annulus=[a,b],**symmetry(sci,err,dq,pred,a,b)) for a,b in ((3,7),(4,8))]
        results.append(dict(id=identity,predictedXY=pred.tolist(),uncorrectedXY=uncorrected.tolist(),wingSymmetry=outcomes))
worst=max(max(r[key] for r in folds) for key in ('forwardPx','reversePx'))
value=dict(schema='BKL046_F300X_TRANSLATION_OMITTED_ANCHOR_RESULT_V1',protocolSha256=digest,
           inputArchiveSha256=p['inputSha256'],folds=folds,worstResidualPx=worst,
           diagnosticThresholdPx=p['maxHeldOutResidualPx'],belowThreshold=worst<=p['maxHeldOutResidualPx'],
           fitAngularShiftArcsec=shift.tolist(),p330eHeldOut=results,commonVisitOnly=True,
           crossVisitTransferEstablished=False,scientificClosures=0)
with Path(sys.argv[2]).open('xb') as handle:
    handle.write((json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps(value))
