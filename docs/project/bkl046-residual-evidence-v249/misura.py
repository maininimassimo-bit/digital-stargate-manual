from hashlib import file_digest,sha256
from pathlib import Path
import json
import sys

base=Path(__file__).parent
mdw=Path('O:/BKL046-IC1805-MDW-referencia-v1')
raw=(base/'protocollo.json').read_bytes()
policy_sha=sha256(raw).hexdigest()
assert policy_sha=='2d4c61250a2bff62d0f20c9f062a4ff06d7ebb70dc6fd32e761fea77e36ee4f9'
p=json.loads(raw)
sys.path.insert(0,sys.argv[1])
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np

def check(path,pin):
    with path.open('rb') as f:
        assert file_digest(f,'sha256').hexdigest()==pin
    return path

table=check(base/'wham-dr1-pointings.fits',p['whamSha256'])
original=check(mdw/'1816-calibrated.fits',p['mdwOriginalSha256'])
infilled=check(mdw/'1816-star-removed.fits',p['mdwStarRemovedSha256'])
ref=SkyCoord(*[deg*u.deg for deg in p['skyCenterICRS']])
with fits.open(table) as hd:
    data=hd['WHAM_SS-TOTAL'].data
    assert hd['WHAM_SS-TOTAL'].columns['INTEN'].unit=='RAYLEIGH'
    directions=SkyCoord(l=data['GAL-LON']*u.deg,b=data['GAL-LAT']*u.deg,frame='galactic').icrs
    offset=ref.separation(directions).deg
    chosen=sorted(np.flatnonzero(offset<=p['candidateRadiusDeg']),key=lambda i:(offset[i],int(data[i]['BLOCK']),int(data[i]['POINTING'])))
    entries=[(directions[i],float(offset[i]),float(data[i]['INTEN']),float(data[i]['ERROR']),bool(data[i]['STAR']),
              int(data[i]['BLOCK']),int(data[i]['POINTING'])) for i in chosen]

def beam_data(radius,arcsec):
    ds=arcsec/3600
    axis=np.arange(-radius,radius+ds,ds)
    x,y=np.meshgrid(axis,axis)
    r=np.hypot(x,y)
    hits=r<=radius
    angles=np.arctan2(x[hits],y[hits])*u.rad
    rng=r[hits]
    return angles,rng*u.deg,np.sinc(rng/180)

beams={f'{r:.2f}/{s}':beam_data(r,s) for r in (p['beamRadiusDeg'],p['beamSensitivityRadiusDeg']) for s in p['gridArcsec']}
rows=[]
with fits.open(original) as src,fits.open(infilled) as rep:
    assert src[0].header['BUNIT']==rep[0].header['BUNIT']=='Jy'
    assert src[0].shape==rep[0].shape and src[0].shape==(4000,4000)
    wcs=WCS(src[0].header)
    other=WCS(rep[0].header)
    for sky,dis,rayleigh,error,star,block,point in entries:
        measurements={}
        good_wham=not star and np.isfinite(error) and error>0 and np.isfinite(rayleigh)
        for key,(angles,range_angle,weights) in beams.items():
            samples=sky.directional_offset_by(angles,range_angle)
            sx,sy=wcs.world_to_pixel(samples)
            xx,yy=np.rint(sx).astype(int),np.rint(sy).astype(int)
            ox,oy=other.world_to_pixel(samples)
            assert np.allclose(sx,ox,rtol=0,atol=1e-5) and np.allclose(sy,oy,rtol=0,atol=1e-5)
            inside=(xx>=0)&(yy>=0)&(xx<4000)&(yy<4000)
            geometric=float(np.sum(weights[inside])/np.sum(weights))
            s=src[0].data[yy[inside],xx[inside]]
            r=rep[0].data[yy[inside],xx[inside]]
            direct=np.isfinite(s)&np.isfinite(r)&(s==r)
            coverage=float(np.sum(weights[inside][direct])/np.sum(weights))
            supported=good_wham and geometric>=p['minimumGeometricCoverage'] and coverage>=p['minimumDirectCoverage']
            mean=float(np.average(s[direct],weights=weights[inside][direct])) if supported else None
            measurements[key]=dict(geometric=geometric,direct=coverage,meanJy=mean)
        rows.append(dict(block=block,pointing=point,ra=float(sky.ra.deg),dec=float(sky.dec.deg),distance=dis,
                         whamRayleigh=rayleigh if np.isfinite(rayleigh) else None,errorRayleigh=error if np.isfinite(error) else None,
                         star=star,whamQualityOK=bool(good_wham),beams=measurements))
assert len({(r['block'],r['pointing']) for r in rows})==len(rows)

def statistic(table,key):
    if len(table)<3:
        return None
    def rank(a):
        _,ix,count=np.unique(a,return_inverse=True,return_counts=True)
        return (np.cumsum(count)-(count-1)/2)[ix]
    x=rank([r['whamRayleigh'] for r in table])
    y=rank([r['beams'][key]['meanJy'] for r in table])
    return float(np.corrcoef(x,y)[0,1])

statistics={}
for key in beams:
    valid=[r for r in rows if r['beams'][key]['meanJy'] is not None]
    nonoverlap=[]
    coords=[]
    for r in valid:
        coord=SkyCoord(r['ra']*u.deg,r['dec']*u.deg)
        if all(coord.separation(y).deg>=p['minimumNonoverlapDeg'] for y in coords):
            nonoverlap.append(r)
            coords.append(coord)
    omissions=[statistic(valid[:i]+valid[i+1:],key) for i in range(len(valid))]
    omissions=[x for x in omissions if x is not None]
    statistics[key]=dict(eligible=len(valid),aboveMinimum=len(valid)>=p['minimumComparisonPointings'],spearman=statistic(valid,key),
                         nonoverlap=len(nonoverlap),nonoverlapSpearman=statistic(nonoverlap,key),
                         nonoverlapIds=[[r['block'],r['pointing']] for r in nonoverlap],
                         blocks=sorted({r['block'] for r in valid}),
                         leaveOneOutRange=[min(omissions),max(omissions)] if omissions else None)
report=dict(schema='BKL046_IC1805_WHAM_POINTING_ANALYSIS_V1',protocolSha256=policy_sha,pointings=len(rows),qualityExcluded=sum(not r['whamQualityOK'] for r in rows),
            statistics=statistics,rows=rows,absoluteCalibrationEstablished=False,scientificClosures=0)
with Path(sys.argv[2]).open('xb') as f:
    f.write((json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps({k:v for k,v in report.items() if k!='rows'}))
