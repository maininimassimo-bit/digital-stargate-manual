from contextlib import ExitStack
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

base=Path(__file__).parent
prior=Path('O:/BKL046-WFC3-P330E-riferimenti-F300X-replica-v1')
first=Path('O:/BKL046-WFC3-P330E-riferimenti-MAST-v1')
raw=(base/'protocollo.json').read_bytes()
policy_sha=sha256(raw).hexdigest()
assert policy_sha=='ad20332c6d6ec6d0305420043248511544e6177d32d1ef70fa46cb7d6de85037'
policy=json.loads(raw)
prior_bytes=(prior/(prior.name+'.zip')).read_bytes()
assert sha256(prior_bytes).hexdigest()==policy['priorArchiveSha256']
sys.path.insert(0,sys.argv[1])
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

def h(raw):
    return sha256(raw).hexdigest()

with ZipFile(BytesIO(prior_bytes)) as z:
    preceding=json.loads(z.read('riscontro.json'))
    pins={r['id']:(r['fitsSha256'],r['reportSha256']) for r in preceding['observations']}
    ids=policy['fitExposures']+policy['heldOutExposures']
    predictions={}
    for run in ids:
        source=(first/'centroidi.json').read_bytes() if run=='ie6y54a4q' else z.read(run+'.json')
        assert h(source)==pins[run][1]
        predictions[run]={r['source']:r['predictedXY'] for r in json.loads(source)['measurements'] if r['chip']==policy['chip']}
    sources=sorted(set.intersection(*(set(v) for v in predictions.values())))
    assert len(sources)==7 and all(len(v)==7 for v in predictions.values())

def local_matrix(wcs,center):
    x,y=center
    sky=wcs.pixel_to_world([x,x+1,x],[y,y,y+1])
    dx,dy=sky[0].spherical_offsets_to(sky[1:])
    matrix=np.asarray([dx.arcsec,dy.arcsec])
    assert np.isfinite(matrix).all() and abs(np.linalg.det(matrix))>1e-4
    return matrix

def stamp(science,error,quality,center):
    x,y=center
    xi,yi=round(x),round(y)
    w=policy['patchHalfWidthPix']
    ys,xs=slice(yi-w,yi+w+1),slice(xi-w,xi+w+1)
    sci= science[ys,xs].astype(float)
    err= error[ys,xs].astype(float)
    dq=quality[ys,xs]
    if sci.shape!=(2*w+1,2*w+1):
        raise ValueError('Patch outside CCD support')
    yg,xg=np.mgrid[yi-w:yi+w+1,xi-w:xi+w+1]
    xy=np.stack((xg-x,yg-y),axis=-1)
    good=(dq==0)&np.isfinite(sci)&np.isfinite(err)&(err>0)
    weights=1/(err[good]**2)
    if len(weights)<25:
        raise ValueError('Insufficient background pixel support')
    flux=sci[good]
    centered=flux-np.average(flux,weights=weights)
    return xy,good,weights,centered

def evidence(model,grid):
    xy,good,weights,centered,transform=model
    device_offsets=grid@transform.T
    d=xy[None,:,:,:]-device_offsets[:,None,None,:]
    g=np.exp(-np.sum(d*d,axis=-1)/(2*policy['templateSigmaPix']**2))
    use=g[:,good]
    coverage=np.sum(use*use,axis=1)/np.sum(g*g,axis=(1,2))
    template=use-(use@weights/np.sum(weights))[:,None]
    score=template@(weights*centered)
    precision=(template*template)@weights
    valid=(coverage>=policy['minTemplateEnergyFraction']) & (precision>0)
    return np.where(valid,score,0),np.where(valid,precision,0),valid

half=policy['gridHalfWidthPix']
step=policy['gridStepPix']
grid=np.array([(x,y) for y in np.arange(-half,half+step,step) for x in np.arange(-half,half+step,step)])
n_fit=len(policy['fitExposures'])

def evaluate(models):
    ev=[evidence(model,grid) for model in models]
    def group(part):
        score,precision,valid=(np.sum(np.asarray(x),axis=0) for x in zip(*part,strict=True))
        ok=valid>=policy['minContributingFramesPerGroup']
        out=np.divide(score,np.sqrt(precision),out=np.full(len(grid),np.nan),where=ok & (precision>0))
        return out,valid
    s,s_support=group(ev[:n_fit])
    t,t_support=group(ev[n_fit:])
    if np.all(np.isnan(s)) or np.all(np.isnan(t)):
        return dict(accepted=False,status='INSUFFICIENT_DQ_ENERGY',fitMaxFrames=int(max(s_support)),heldOutMaxFrames=int(max(t_support)))
    a,b=np.nanargmax(s),np.nanargmax(t)
    test=float(t[a]) if np.isfinite(t[a]) else None
    diff=float(np.linalg.norm(grid[a]-grid[b]))
    flags=[]
    if s[a]<policy['minSNR']:
        flags.append('FIT_LOW_SNR')
    if test is None or test<policy['minSNR']:
        flags.append('HELD_OUT_LOW_SNR_OR_DQ')
    if diff>policy['maxPeakDisagreementPix']:
        flags.append('PEAK_DISAGREEMENT')
    if max(abs(grid[a]))>=half or max(abs(grid[b]))>=half:
        flags.append('SEARCH_BOUNDARY')
    return dict(accepted=not flags,status='PASS' if not flags else 'REJECTED',reasons=flags,fitOffset=grid[a].tolist(),
                independentPeakOffset=grid[b].tolist(),peakDistance=diff,fitSnr=float(s[a]),heldOutSnrAtFit=test,
                heldOutPeakSnr=float(t[b]),fitFrames=int(s_support[a]),heldOutFrames=int(t_support[a]))

def measure():
    output=[]
    with ExitStack() as stack:
        arrays={}
        for run in ids:
            read_root=first if run=='ie6y54a4q' else prior
            path=read_root/(run+'_flc.fits')
            with path.open('rb') as handle:
                assert file_digest(handle,'sha256').hexdigest()==pins[run][0]
            hd=stack.enter_context(fits.open(path,memmap=True))
            assert hd[0].header['FILTER']=='F300X' and hd['SCI',1].header['CCDCHIP']==policy['chip']
            arrays[run]=(hd['SCI',1].data,hd['ERR',1].data,hd['DQ',1].data,WCS(hd['SCI',1].header,hd))
        for source in sources:
            ref=ids[0]
            wref=local_matrix(arrays[ref][-1],predictions[ref][source])
            for displacement in [(0,0),*policy['controlDisplacementsPix']]:
                models=[]
                for run in ids:
                    sci,err,dq,wcs=arrays[run]
                    prediction=predictions[run][source]
                    transform=np.linalg.solve(local_matrix(wcs,prediction),wref)
                    center=prediction+transform@np.asarray(displacement)
                    models.append((*stamp(sci,err,dq,center),transform))
                score=evaluate(models)
                output.append(dict(source=source,displacement=list(displacement),referenceXY=predictions[ref][source],**score))
    return output

records=measure()
targets=[r for r in records if r['displacement']==[0,0]]
controls=[r for r in records if r['displacement']!=[0,0]]
qualified=[r for r in targets if r['accepted']]
full_rank=False
if len(qualified)>=policy['minAffineAnchors']:
    coordinates=np.asarray([r['referenceXY'] for r in qualified])
    design=np.column_stack((np.ones(len(coordinates)),(coordinates-coordinates.mean(axis=0))/1000))
    full_rank=all(np.linalg.matrix_rank(np.delete(design,i,axis=0))==3 for i in range(len(design)))
report=dict(schema='BKL046_F300X_DQ_MASKED_JOINT_RESULT_V1',protocolSha256=policy_sha,
            priorArchiveSha256=policy['priorArchiveSha256'],fits={key:pins[key][0] for key in ids},
            fit=ids[:n_fit],heldOut=ids[n_fit:],testedCandidates=len(targets),heldOutConfirmedAnchors=len(qualified),
            offsetControls=len(controls),acceptedOffsetControls=sum(r['accepted'] for r in controls),
            affineLeaveOneOutGeometry=full_rank,records=records,crossVisitTransferEstablished=False,scientificClosures=0)
out=Path(sys.argv[2])
with out.open('xb') as f:
    f.write((json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps({k:v for k,v in report.items() if k not in ('records','fits')}))
for row in targets:
    print(json.dumps(row))
