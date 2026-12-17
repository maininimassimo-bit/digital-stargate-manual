from collections import defaultdict
from contextlib import ExitStack
from hashlib import file_digest,sha256
from itertools import combinations
from pathlib import Path
import json
import sys

base=Path(__file__).parent
old=Path('O:/BKL046-IC1805-MDW-referencia-v1')
first=Path('O:/BKL046-IC1805-WHAM-MDW-v1')
policy=(base/'protocollo.json').read_bytes()
receipts=(base/'acquisizione.json').read_bytes()
p=json.loads(policy)
groups=json.loads(receipts)
ordered_fields=[r['field'] for r in p['tiles']]
assert len(ordered_fields)==4 and len(groups)==8
sys.path.insert(0,sys.argv[1])
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import NoConvergence, WCS
from astropy.wcs.utils import wcs_to_celestial_frame
import numpy as np

def check(path,want):
    with path.open('rb') as f:
        assert file_digest(f,'sha256').hexdigest()==want
    return path

wham=check(first/'wham-dr1-pointings.fits',p['whamSha256'])
ref=SkyCoord(*[v*u.deg for v in p['skyCenterICRS']])
with fits.open(wham) as hd:
    table=hd['WHAM_SS-TOTAL'].data
    coords=SkyCoord(l=table['GAL-LON']*u.deg,b=table['GAL-LAT']*u.deg,frame='galactic').icrs
    delta=coords.separation(ref).deg
    entries=sorted(np.flatnonzero(delta<=p['candidateRadiusDeg']),key=lambda i:(delta[i],int(table[i]['BLOCK']),int(table[i]['POINTING'])))
    wham_rows=[(coords[i],int(table[i]['BLOCK']),int(table[i]['POINTING']),float(table[i]['INTEN']),float(table[i]['ERROR']),bool(table[i]['STAR'])) for i in entries]
assert len(wham_rows)==34

def beam(radius):
    step=p['spacingArcsec']/3600
    n=int(radius/step)
    side=np.arange(-n,n+1)*step
    x,y=np.meshgrid(side,side)
    r=np.hypot(x,y)
    hits=r<=radius
    return np.arctan2(x[hits],y[hits])*u.rad,r[hits]*u.deg,np.sinc(r[hits]/180)

def check_tile(cln,raw):
    a,b=cln[0],raw[0]
    assert a.shape==b.shape==(4000,4000)
    assert a.header['BUNIT']==b.header['BUNIT']=='Jy'
    w,check_w=WCS(a.header),WCS(b.header)
    xs=np.array([0,0,3999,3999,1999.5])
    ys=np.array([0,3999,0,3999,1999.5])
    u1=w.pixel_to_world(xs,ys)
    u2=check_w.pixel_to_world(xs,ys)
    assert np.max(u1.separation(u2).arcsec)<1e-5
    return w,a.data,b.data

overlap=defaultdict(list)
def mosaic(sky,weights,tiles,collect_overlap):
    n=len(sky)
    best=np.full(n,np.inf)
    assignment=np.full(n,-1)
    assigned=np.full(n,np.nan)
    values=[]
    wcs_rejected=0
    for i,(field,center,w,a,b) in enumerate(tiles):
        assert w.wcs.lng==0 and w.wcs.lat==1
        d=center.separation(sky).deg
        candidate=np.flatnonzero(d<3.0)
        world=sky[candidate].transform_to(wcs_to_celestial_frame(w)).spherical
        coordinates=np.column_stack((world.lon.deg,world.lat.deg))
        solved=np.zeros(n,dtype=bool)
        x=np.zeros(n,dtype=float)
        y=np.zeros(n,dtype=float)
        converged=np.ones(len(candidate),dtype=bool)
        if len(candidate):
            try:
                result=w.all_world2pix(coordinates,0,tolerance=1e-7,maxiter=30,adaptive=True)
            except NoConvergence as exc:
                result=exc.best_solution
                for index in (exc.divergent,exc.slow_conv):
                    if index is not None:
                        converged[index]=False
            valid=np.isfinite(result).all(axis=1)&converged
            x[candidate[valid]],y[candidate[valid]]=result[valid].T
            solved[candidate[valid]]=True
        xi,yi=np.rint(x).astype(int),np.rint(y).astype(int)
        inside=solved&(xi>=0)&(xi<4000)&(yi>=0)&(yi<4000)
        actual=w.pixel_to_world(x[inside],y[inside])
        mismatch=np.flatnonzero(inside)[actual.separation(sky[inside]).arcsec>=0.01]
        wcs_rejected+=len(mismatch)+int(np.count_nonzero(~converged))
        inside[mismatch]=False
        on_tile=np.flatnonzero(inside)
        before=a[yi[inside],xi[inside]]
        filled=b[yi[inside],xi[inside]]
        direct=np.isfinite(before)&np.isfinite(filled)&(before==filled)
        registered=np.full(n,np.nan)
        registered[on_tile[direct]]=before[direct]
        values.append(registered)
        choose=inside&(d<best)
        best[choose]=d[choose]
        assignment[choose]=i
        assigned[choose]=registered[choose]
    if collect_overlap:
        for i,j in combinations(range(len(tiles)),2):
            a,b=values[i],values[j]
            match=np.isfinite(a)&np.isfinite(b)
            if np.any(match):
                overlap[(tiles[i][0],tiles[j][0])].extend((a[match]-b[match]).tolist())
    good=np.isfinite(assigned)
    geom=float(np.sum(weights[assignment>=0])/np.sum(weights))
    valid=float(np.sum(weights[good])/np.sum(weights))
    sample=float(np.average(assigned[good],weights=weights[good])) if geom>=p['minimumGeometricCoverage'] and valid>=p['minimumDirectCoverage'] else None
    return dict(geometric=geom,direct=valid,meanJy=sample,wcsRejectedTileSamples=wcs_rejected,tileDirectSamples={tiles[i][0]:int(np.sum(good&(assignment==i))) for i in range(len(tiles))})

grids={f'{r:.2f}':beam(r) for r in p['annularBeamRadiiDeg']}
rows=[]
with ExitStack() as stack:
    tiles=[]
    for info in p['tiles']:
        field=info['field']
        files={r['kind']:check((old if field=='1816' else base)/r['file'],r['sha256']) for r in groups if r['field']==field}
        cal,inc=(stack.enter_context(fits.open(files[key])) for key in ('Calibrated','Star-Removed'))
        coords=SkyCoord(*[v*u.deg for v in info['centerDegrees']])
        tiles.append((field,coords,*check_tile(inc,cal)))
    for sky,b,pt,value,error,star in wham_rows:
        good=bool(not star and np.isfinite(value) and np.isfinite(error) and error>0)
        forms={}
        for key,(angles,radius,weight) in grids.items():
            directions=sky.directional_offset_by(angles,radius)
            forms[key]=mosaic(directions,weight,tiles,collect_overlap=key=='0.50')
        rows.append(dict(block=b,pointing=pt,intensity=value if np.isfinite(value) else None,
                         error=error if np.isfinite(error) else None,star=star,quality=good,
                         ra=float(sky.ra.deg),dec=float(sky.dec.deg),beams=forms))

def rank(values):
    _,inverse,counts=np.unique(values,return_inverse=True,return_counts=True)
    return (np.cumsum(counts)-(counts-1)/2)[inverse]
def corr(rows,key):
    if len(rows)<3:
        return None
    a=rank([r['intensity'] for r in rows])
    b=rank([r['beams'][key]['meanJy'] for r in rows])
    return None if np.std(a)==0 or np.std(b)==0 else float(np.corrcoef(a,b)[0,1])
def summary(rows,key):
    selected=[]
    centers=[]
    for r in rows:
        sky=SkyCoord(r['ra']*u.deg,r['dec']*u.deg)
        if all(sky.separation(c).deg>=p['minimumNonoverlapDeg'] for c in centers):
            selected.append(r)
            centers.append(sky)
    return dict(count=len(rows),blocks=sorted({r['block'] for r in rows}),spearman=corr(rows,key),
                nominallyDisjointCount=len(selected),nominallyDisjointSpearman=corr(selected,key),
                nominallyDisjointIds=[[r['block'],r['pointing']] for r in selected],
                meetsCount=len(rows)>=p['minimumComparisonPointings'])

stats={}
for key in grids:
    covered=[r for r in rows if r['quality'] and r['beams'][key]['meanJy'] is not None]
    stats[key]={'all':summary(covered,key),'previousBlock':summary([r for r in covered if r['block']==p['priorBlock']],key),
                'heldOutBlocks':summary([r for r in covered if r['block']!=p['priorBlock']],key)}
sample_overlap=[]
for key,array in sorted(overlap.items()):
    v=np.array(array)
    sample_overlap.append(dict(tiles=list(key),quadratureOccurrences=len(v),medianDifferenceJy=float(np.median(v)),
                               madJy=float(np.median(np.abs(v-np.median(v))))))

result=dict(schema='BKL046_WHAM_MDW_FOUR_TILE_RESULT_V1',statistics=stats,pointings=rows,
            overlapDiagnostic=sample_overlap,absoluteCalibrationEstablished=False,scientificClosures=0,
            protocolSha256=sha256(policy).hexdigest(),sourceReceiptSha256=sha256(receipts).hexdigest())
with Path(sys.argv[2]).open('xb') as handle:
    handle.write((json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps(dict(stats=stats,overlap=sample_overlap)))
