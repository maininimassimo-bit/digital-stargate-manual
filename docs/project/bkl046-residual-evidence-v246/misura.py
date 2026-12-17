from collections import Counter
from hashlib import file_digest,sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import sys
from zipfile import ZipFile

base=Path(__file__).parent
translation=Path('O:/BKL046-WFC3-P330E-F300X-traslazione-v1')
joint=Path('O:/BKL046-WFC3-P330E-F300X-congiunto-v1')
remaining=Path('O:/BKL046-WFC3-P330E-riferimenti-F300X-replica-v1')
policy_bytes=(base/'protocollo.json').read_bytes()
policy_hash=sha256(policy_bytes).hexdigest()
assert policy_hash=='bd90fda9ffb7f1b639e5229ab08cf9b5d63d307359eec182c3ff0fb84c4194b0'
p=json.loads(policy_bytes)
sys.path.insert(0,sys.argv[1])
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

def read_archive(directory,pin,leaf):
    raw=(directory/(directory.name+'.zip')).read_bytes()
    assert sha256(raw).hexdigest()==pin
    with ZipFile(BytesIO(raw)) as z:
        return json.loads(z.read(leaf))

targets=read_archive(translation,p['translationArchiveSha256'],'riscontro.json')['p330eHeldOut']
pins=read_archive(joint,p['jointArchiveSha256'],'riscontro.json')['fits']
assert len(targets)==2

def interpolate(sci,err,dq,xy):
    floor=np.floor(xy).astype(int)
    fx,fy=np.moveaxis(xy-floor,-1,0)
    x,y=np.moveaxis(floor,-1,0)
    assert np.min(x)>=0 and np.min(y)>=0 and np.max(x)+1<sci.shape[1] and np.max(y)+1<sci.shape[0]
    xi=np.stack([x,x+1,x,x+1],axis=-1)
    yi=np.stack([y,y,y+1,y+1],axis=-1)
    coeff=np.stack([(1-fx)*(1-fy),fx*(1-fy),(1-fx)*fy,fx*fy],axis=-1)
    v,sigma=sci[yi,xi],err[yi,xi]
    valid=np.all((dq[yi,xi]==0)&np.isfinite(v)&np.isfinite(sigma)&(sigma>0),axis=-1)
    return np.sum(coeff*v,axis=-1),np.sum((coeff*sigma)**2,axis=-1),valid

def profile(sci,err,dq,center,inner,outer):
    half=p['searchRadiusPx']
    step=p['gridStepPx']
    side=np.arange(-half,half+step,step)
    grid=np.array([(x,y) for y in side for x in side])
    offsets=np.array([(x,y) for y in range(outer+1) for x in range(-outer,outer+1)
                      if (y>0 or x>0) and inner*inner<x*x+y*y<=outer*outer])
    a,va,ga=interpolate(sci,err,dq,center+grid[:,None,:]+offsets)
    b,vb,gb=interpolate(sci,err,dq,center+grid[:,None,:]-offsets)
    common=np.all(ga&gb,axis=0)
    n=int(np.count_nonzero(common))
    if n<p['minPairs']:
        return dict(status='INSUFFICIENT_DQ_SUPPORT',pairs=n)
    loss=np.mean((a[:,common]-b[:,common])**2/(va[:,common]+vb[:,common]),axis=1)
    ix=int(np.argmin(loss))
    return dict(status='BOUNDARY' if np.max(np.abs(grid[ix]))>=half else 'INTERIOR',
                residualPx=grid[ix].tolist(),pairs=n,bestLoss=float(loss[ix]),
                nominalLoss=float(loss[np.flatnonzero(np.all(grid==0,axis=1))[0]]))

images=[]
for r in targets:
    name=r['id']
    path=remaining/(name+'_flc.fits')
    with path.open('rb') as f:
        assert file_digest(f,'sha256').hexdigest()==pins[name]
    center=np.asarray(r['predictedXY'])
    half=max(max(x) for x in p['annuliPx'])+p['searchRadiusPx']+3
    xi,yi=np.floor(center).astype(int)
    x0,x1,y0,y1=xi-half,xi+half+1,yi-half,yi+half+1
    local=center-[x0,y0]
    with fits.open(path,memmap=True) as hd:
        assert hd['SCI',1].header['CCDCHIP']==2
        wcs=WCS(hd['SCI',1].header,hd)
        sky=wcs.pixel_to_world(*center)
        sci,err,dq=(hd[k,1].data[y0:y1,x0:x1] for k in ('SCI','ERR','DQ'))
        yy,xx=np.mgrid[:sci.shape[0],:sci.shape[1]]
        diagnostics=[]
        for inner,outer in p['annuliPx']:
            obs=profile(sci,err,dq,local,inner,outer)
            if 'residualPx' in obs:
                east,north=sky.spherical_offsets_to(wcs.pixel_to_world(*(center+obs['residualPx'])))
                obs['tangentResidualArcsec']=[east.arcsec,north.arcsec]
            dist=np.hypot(xx-local[0],yy-local[1])
            annulus=(dist>inner)&(dist<=outer)
            flags={str(bit):int(np.count_nonzero((dq[annulus]&bit)!=0)) for bit in p['dqBitDiagnosis']}
            controls=[]
            for offset in p['syntheticOffsetsPx']:
                c=local+offset
                # Known radial control. Only observations use calibrated SCI.
                template=5000/(1+((xx-c[0])**2+(yy-c[1])**2)/9)
                control=profile(template,err,dq,local,inner,outer)
                error=float(np.linalg.norm(np.asarray(control['residualPx'])-offset)) if 'residualPx' in control else None
                controls.append(dict(injected=offset,errorPx=error,passed=error is not None and error<=p['syntheticTolerancePx'],**control))
            diagnostics.append(dict(annulus=[inner,outer],pixels=int(np.count_nonzero(annulus)),
                                    flags=flags,observed=obs,synthetic=controls))
        valid=[r['observed']['residualPx'] for r in diagnostics if r['observed']['status']=='INTERIOR']
        span=max((float(np.linalg.norm(np.asarray(a)-b)) for a,b in combinations(valid,2)),default=None)
        images.append(dict(id=name,annuli=diagnostics,withinPoseSpanPx=span))

all_cases=[a for i in images for a in i['annuli']]
residuals=[a['observed']['tangentResidualArcsec'] for a in all_cases if a['observed']['status']=='INTERIOR']
span=max((float(np.linalg.norm(np.asarray(a)-b)) for a,b in combinations(residuals,2)),default=None)
synthetic=[c for a in all_cases for c in a['synthetic']]
supported=sum(a['observed']['status']=='INTERIOR' for a in all_cases)
qualified=supported==len(all_cases) and all(a['withinPoseSpanPx']<=p['maxWithinPoseSpanPx'] for a in images) and span<=p['maxWcsCorrectedBetweenPoseSpanArcsec'] and all(x['passed'] for x in synthetic)
value=dict(schema='BKL046_F300X_OUTER_WING_CENTROID_RESULT_V1',protocolSha256=policy_hash,analysis=images,
           observedInteriorCases=supported,totalCases=len(all_cases),tangentSpanArcsec=span,syntheticPassed=sum(a['passed'] for a in synthetic),
           syntheticTests=len(synthetic),internalScreenPassed=qualified,crossVisitTransferEstablished=False,scientificClosures=0)
with Path(sys.argv[2]).open('xb') as f:
    f.write((json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps({k:v for k,v in value.items() if k!='analysis'}))
for im in images:
    print(im['id'],im['withinPoseSpanPx'],[(a['annulus'],a['flags'],a['observed']) for a in im['annuli']])
