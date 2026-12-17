from hashlib import file_digest,sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import sys
from zipfile import ZipFile

base=Path(__file__).parent
prior=Path('O:/BKL046-IC1805-WHAM-MDW-esteso-v1')
earlier=Path('O:/BKL046-IC1805-MDW-referencia-v1')
policy=(base/'protocollo.json').read_bytes()
policy_hash=sha256(policy).hexdigest()
assert policy_hash=='58f9b57ed07bbf833899c9ec512d6e9c228f40e56c92de8349e2fce296b68f3d'
p=json.loads(policy)
sys.path.insert(0,sys.argv[1])
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS,NoConvergence
from astropy.wcs.utils import wcs_to_celestial_frame
import numpy as np

raw=(prior/(prior.name+'.zip')).read_bytes()
assert sha256(raw).hexdigest()==p['priorArchiveSha256']
with ZipFile(BytesIO(raw)) as z:
    receipt=z.read('acquisizione.json')
    old=z.read('protocollo.json')
ids=[x['field'] for x in json.loads(old)['tiles']]
by_field={}
for r in json.loads(receipt):
    path=(earlier if r['field']=='1816' else prior)/r['file']
    assert path.stat().st_size==r['bytes']
    with path.open('rb') as f:
        assert file_digest(f,'sha256').hexdigest()==r['sha256']
    by_field.setdefault(r['field'],{})[r['kind']]=path

half=p['halfWidthDeg']
step=p['gridArcsec']/3600
axis=(np.arange(round(2*half/step))+0.5)*step-half
y,x=np.meshgrid(axis,axis,indexing='ij')
x=x.ravel()
y=y.ravel()
width=p['blockDegrees']
bx,by=(np.floor((a+half)/width).astype(int) for a in (x,y))
margin=np.minimum.reduce([(x+half)-bx*width,(bx+1)*width-(x+half),(y+half)-by*width,(by+1)*width-(y+half)])
keep=margin>=p['bufferDeg']
x,y,bx,by=(z[keep] for z in (x,y,bx,by))
assert bx.max()<100 and by.max()<100
ids_sky=100*by+bx
center=SkyCoord(*[a*u.deg for a in p['centerICRS']])
sky=center.spherical_offsets_by(x*u.deg,y*u.deg)

def project(w,selected):
    coords=selected.transform_to(wcs_to_celestial_frame(w)).spherical
    v=np.column_stack((coords.lon.deg,coords.lat.deg))
    converged=np.ones(len(selected),dtype=bool)
    try:
        pix=w.all_world2pix(v,0,tolerance=1e-7,maxiter=30,adaptive=True)
    except NoConvergence as exc:
        pix=exc.best_solution
        for fail in (exc.divergent,exc.slow_conv):
            if fail is not None:
                converged[fail]=False
    complete=converged&np.isfinite(pix).all(axis=1)
    bounds=complete&np.all((pix>=-0.5)&(pix<3999.5),axis=1)
    index=np.flatnonzero(bounds)
    xx,yy=pix[index].T
    close=w.pixel_to_world(xx,yy).separation(selected[index]).arcsec<0.01
    return index[close],np.rint(xx[close]).astype(int),np.rint(yy[close]).astype(int)

images={}
for tile in json.loads(old)['tiles']:
    id=tile['field']
    point=SkyCoord(*[a*u.deg for a in tile['centerDegrees']])
    selected=np.flatnonzero(sky.separation(point).deg<3)
    paths=by_field[id]
    with fits.open(paths['Calibrated']) as c,fits.open(paths['Star-Removed']) as r:
        assert c[0].shape==r[0].shape==(4000,4000) and c[0].header['BUNIT']==r[0].header['BUNIT']=='Jy'
        w,other=WCS(c[0].header),WCS(r[0].header)
        q=np.array([0,3999,0,3999,2000])
        v=np.array([0,0,3999,3999,2000])
        assert np.max(w.pixel_to_world(q,v).separation(other.pixel_to_world(q,v)).arcsec)<1e-5
        local,xx,yy=project(w,sky[selected])
        raw,corrected=c[0].data[yy,xx],r[0].data[yy,xx]
        common=np.isfinite(raw)&np.isfinite(corrected)&(raw==corrected)
        measurements=np.full(len(sky),np.nan)
        measurements[selected[local[common]]]=raw[common]
        images[id]=measurements

pairs=[]
for a,b in combinations(ids,2):
    use=np.isfinite(images[a])&np.isfinite(images[b])
    diff=images[a][use]-images[b][use]
    blocks=ids_sky[use]
    fit,validation=[],[]
    for code in np.unique(blocks):
        values=diff[blocks==code]
        if len(values)<p['minSamplesPerBlock']:
            continue
        rec=dict(block=int(code),n=len(values),medianJy=float(np.median(values)))
        (fit if (code//100+code%100)%2==0 else validation).append(rec)
    pairs.append(dict(tiles=[a,b],training=fit,heldOut=validation,validPixels=int(np.sum(use))))

free=[a for a in ids if a!=p['anchorField']]
equations=[]
data=[]
for edge in pairs:
    if len(edge['training'])>=p['minTrainBlocksPerPair']:
        a,b=edge['tiles']
        equations.append([int(k==a)-int(k==b) for k in free])
        data.append(float(np.median([v['medianJy'] for v in edge['training']])))
fit,_,rank,_=np.linalg.lstsq(equations,data,rcond=None)
assert rank==len(free)
shifts={p['anchorField']:0,**dict(zip(free,fit.tolist(),strict=True))}
for edge in pairs:
    a,b=edge['tiles']
    delta=shifts[a]-shifts[b]
    v=[r['medianJy'] for r in edge['heldOut']]
    edge['offsetJy']=delta
    edge['priorMedianAbsoluteJy']=float(np.median(np.abs(v))) if v else None
    edge['correctedMedianAbsoluteJy']=float(np.median(np.abs(np.asarray(v)-delta))) if v else None
raw_values=[abs(r['medianJy']) for edge in pairs for r in edge['heldOut']]
new_values=[abs(r['medianJy']-edge['offsetJy']) for edge in pairs for r in edge['heldOut']]
raw_median=float(np.median(raw_values))
new_median=float(np.median(new_values))
reduction=1-new_median/raw_median
compared=[e for e in pairs if e['priorMedianAbsoluteJy'] is not None]
passed=reduction>=p['reductionRequired'] and all(e['correctedMedianAbsoluteJy']<=e['priorMedianAbsoluteJy'] for e in compared)
report=dict(schema='BKL046_MDW_SEAM_HOLDOUT_RESULT_V1',protocolSha256=policy_hash,inputArchiveSha256=p['priorArchiveSha256'],
            trainingEdges=len(equations),holdoutEdges=len(compared),heldOutEdgeBlocks=len(raw_values),offsetsRelativeTo1816Jy=shifts,
            rawMedianAbsHeldOutJy=raw_median,correctedMedianAbsHeldOutJy=new_median,reduction=reduction,
            improvedEdges=sum(e['correctedMedianAbsoluteJy']<e['priorMedianAbsoluteJy'] for e in compared),
            pairs=pairs,additiveScreenPassed=passed,appliedToWHAM=False,scientificClosures=0)
with Path(sys.argv[2]).open('xb') as f:
    f.write((json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps({k:v for k,v in report.items() if k!='pairs'}))
for e in compared:
    print(e['tiles'],len(e['training']),len(e['heldOut']),e['priorMedianAbsoluteJy'],e['correctedMedianAbsoluteJy'])
