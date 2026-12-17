from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

base=Path(__file__).parent
raw=(base/'protocollo.json').read_bytes()
policy_sha=sha256(raw).hexdigest()
assert policy_sha=='d8edef0869995c4991ed16c3ccbc629fae5be216134e309d98f58354dfe65732'
p=json.loads(raw)
sys.path.insert(0,sys.argv[1])
import numpy as np
from astropy.io import fits

def snapshot(directory,pin,leaf):
    parent=Path('O:/')/directory
    raw=(parent/(parent.name+'.zip')).read_bytes()
    assert sha256(raw).hexdigest()==pin
    with ZipFile(BytesIO(raw)) as z:
        return json.loads(z.read(leaf))

targets={
 'IC1805':snapshot('BKL046-IC1805-MDW-giunzioni-v1',p['ic1805ArchiveSha256'],'wham-corretto.json'),
 'IC1396':snapshot('BKL046-IC1396-MDW-giunzioni-v1',p['ic1396ArchiveSha256'],'wham-relative.json')
}
beam=p['mdwBeam']
rows={field:[x for x in d['pointings'] if x['quality'] and x['beams'][beam]['meanJy'] is not None] for field,d in targets.items()}
assert {f:len(a) for f,a in rows.items()}=={'IC1805':16,'IC1396':13}
lookup={(r['block'],r['pointing']):None for data in rows.values() for r in data}
assert len(lookup)==29
fits_path=base/'wham-kinematics.fits'
with fits_path.open('rb') as f:
    assert file_digest(f,'sha256').hexdigest()==p['kinematicSha256']

def integral(v,flux,var,limit):
    finite=np.isfinite(v)
    assert np.all(~np.isfinite(flux[~finite])) and np.all(~np.isfinite(var[~finite]) | (var[~finite]==0))
    v,flux,var=(a[finite] for a in (v,flux,var))
    sort=np.argsort(v)
    v,flux,var=(a[sort].astype(float) for a in (v,flux,var))
    assert np.all(np.isfinite(v)) and np.all(np.diff(v)>0)
    run=np.diff(v)
    l=np.maximum(v[:-1],-limit)
    r=np.minimum(v[1:],limit)
    valid=(r>l)&(run<=p['maxGapKmS'])&np.isfinite(flux[:-1])&np.isfinite(flux[1:])&np.isfinite(var[:-1])&np.isfinite(var[1:])&(var[:-1]>0)&(var[1:]>0)
    covered=float(np.sum((r-l)[valid])/(2*limit))
    if covered<p['minCoverageFraction']:
        return dict(status='INCOMPLETE',coverage=covered)
    a,b=(l-v[:-1])/run,(r-v[:-1])/run
    # Coefficients of each native endpoint in the integrated piecewise-linear segment.
    right=np.where(valid,(b*b-a*a)*run/2,0)
    left=np.where(valid,r-l-right,0)
    weight=np.concatenate((left,[0]))+np.concatenate(([0],right))
    used=weight>0
    result=float(weight[used]@flux[used])
    diagonal=float(np.sqrt((weight[used]**2)@var[used]))
    return dict(status='MEASURED',coverage=covered,intensityRayleigh=result,diagonalNoiseRayleigh=diagonal)

with fits.open(fits_path,memmap=True) as hd:
    table=hd['WHAM_SS']
    assert table.columns['DATA'].unit=='RAYLEIGH/(KM/S)' and table.columns['INTEN'].unit=='RAYLEIGH'
    for row in table.data:
        ident=int(row['BLOCK']),int(row['POINTING'])
        if ident not in lookup:
            continue
        assert lookup[ident] is None
        assert not row['STAR'] and row['ERROR']>0
        fit={str(w):integral(row['VELOCITY'],row['DATA'],row['VARIANCE'],w) for w in p['windowsKmS']}
        lookup[ident]=dict(rawIntensityR=float(row['INTEN']),rawErrorR=float(row['ERROR']),windows=fit)
    assert all(v is not None for v in lookup.values())

def rank(x):
    _,inv,n=np.unique(x,return_inverse=True,return_counts=True)
    return (np.cumsum(n)-(n-1)/2)[inv]
def stat(x,y):
    if len(x)<3:
        return None
    return float(np.corrcoef(rank(x),rank(y))[0,1])
result={}
for field,data in rows.items():
    outputs=[]
    for r in data:
        ident=r['block'],r['pointing']
        v=lookup[ident]
        assert np.isclose(r['intensity'],v['rawIntensityR'],rtol=0,atol=1e-6)
        assert np.isclose(r['error'],v['rawErrorR'],rtol=0,atol=1e-6)
        outputs.append(dict(id=list(ident),mdwJy=r['beams'][beam]['meanJy'],**v))
    previous=targets[field]['statistics'][beam]
    ids=previous['heldOutBlocks']['nominallyDisjointIds'] if field=='IC1805' else previous['all']['nominallyDisjointIds']
    subgroups={'all':outputs,'frozenDisjoint':[r for r in outputs if r['id'] in ids]}
    summary={}
    for group, subset in subgroups.items():
        comparisons={}
        for window in ('60','80','95'):
            overlap=[r for r in subset if r['windows']['80']['status']=='MEASURED' and r['windows'][window]['status']=='MEASURED']
            baseline=[r['windows']['80']['intensityRayleigh'] for r in overlap]
            tested=[r['windows'][window]['intensityRayleigh'] for r in overlap]
            difference=np.asarray(tested)-np.asarray(baseline)
            mdw=[r['mdwJy'] for r in overlap]
            previous_r=[r['rawIntensityR'] for r in overlap]
            comparisons[window]=dict(common=len(overlap),rankRelease=stat(previous_r,mdw),rankRecomputed80=stat(baseline,mdw),
                rankWindow=stat(tested,mdw),medianDifferenceVs80R=float(np.median(difference)) if len(overlap) else None,
                maxAbsoluteDifferenceVs80R=float(np.max(np.abs(difference))) if len(overlap) else None)
        native=[r for r in subset if r['windows']['60']['status']=='MEASURED']
        native_r=[r['windows']['60']['intensityRayleigh'] for r in native]
        release_r=[r['rawIntensityR'] for r in native]
        y=[r['mdwJy'] for r in native]
        comparisons['60VersusRelease']=dict(common=len(native),rank60=stat(native_r,y),
            rankRelease=stat(release_r,y),medianDifferenceRayleigh=float(np.median(np.asarray(native_r)-release_r))
            if native else None)
        summary[group]=comparisons
    nominal=[abs(r['rawIntensityR']-r['windows']['80']['intensityRayleigh']) for r in outputs if r['windows']['80']['status']=='MEASURED']
    result[field]=dict(spectra=len(outputs),completeNominal=len(nominal),releaseDifferenceMedianR=float(np.median(nominal)) if nominal else None,
                       releaseDifferenceMaxR=max(nominal,default=None),withinDiagnosticTolerance=sum(x<=p['baselineComparisonToleranceR'] for x in nominal),
                       comparison=summary,pointings=outputs)

value=dict(schema='BKL046_WHAM_VELOCITY_WINDOWS_RESULT_V1',protocolSha256=policy_sha,regions=result,
           continuumOrFilterCalibrated=False,scientificClosures=0)
with Path(sys.argv[2]).open('xb') as f:
    f.write((json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps({f:{k:v for k,v in r.items() if k!='pointings'} for f,r in result.items()}))
