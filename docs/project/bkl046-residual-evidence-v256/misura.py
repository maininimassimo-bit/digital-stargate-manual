from hashlib import sha256
from pathlib import Path
import json
import sys

base=Path(__file__).parent
sys.path.insert(0,sys.argv[1])
import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
praw=(base/'protocollo.json').read_bytes()
rraw=(base/'acquisizione.json').read_bytes()
p=json.loads(praw)
entries=json.loads(rraw)
assert len(p['areas'])==29 and len(entries)==4

def validate(row):
    f=base/row['file']
    raw=f.read_bytes()
    assert len(raw)==row['bytes'] and sha256(raw).hexdigest()==row['sha256']
    return f

step=p['quadratureArcmin']/60
m=int(p['nominalBeamRadiusDeg']/step)
side=np.arange(-m,m+1)*step
x,y=np.meshgrid(side,side)
radius=np.hypot(x,y)
mask=radius<=p['nominalBeamRadiusDeg']
pa=np.arctan2(x[mask],y[mask])*u.rad
dr=radius[mask]*u.deg
weight=np.sinc(radius[mask]/180)
dirs={}
for b in p['areas']:
    center=SkyCoord(l=b['galactic'][0]*u.deg,b=b['galactic'][1]*u.deg,frame='galactic')
    dirs[tuple(b['id'])]=(b['region'],center.directional_offset_by(pa,dr))

fields={}
for field in sorted({e['field'] for e in entries}):
    f={e['kind']:validate(e) for e in entries if e['field']==field}
    with fits.open(f['Ha']) as opened,fits.open(f['HaCC']) as corrected:
        base_hdu,corrected_hdu=opened[0],corrected[0]
        assert base_hdu.header['BUNIT']==corrected_hdu.header['BUNIT']=='R'
        assert base_hdu.shape==corrected_hdu.shape
        h,w=base_hdu.shape
        wa,wb=WCS(base_hdu.header),WCS(corrected_hdu.header)
        results=[]
        for key,(region,sky) in dirs.items():
            x,y=wa.world_to_pixel(sky)
            v,z=wb.world_to_pixel(sky)
            assert np.allclose(x,v,rtol=0,atol=1e-6) and np.allclose(y,z,rtol=0,atol=1e-6)
            px,py=np.rint(x).astype(int),np.rint(y).astype(int)
            inside=(px>=0)&(px<w)&(py>=0)&(py<h)
            a=np.full(len(x),np.nan)
            b=np.full(len(x),np.nan)
            a[inside]=base_hdu.data[py[inside],px[inside]]
            b[inside]=corrected_hdu.data[py[inside],px[inside]]
            observed=np.isfinite(a)&np.isfinite(b)
            coverage=float(np.sum(weight[observed])/np.sum(weight))
            good=coverage>=p['minimumCoverage']
            result=dict(beam=list(key),region=region,coverage=coverage,complete=good)
            if good:
                both=weight[observed]
                result.update(uncorrectedMeanR=float(np.average(a[observed],weights=both)),
                              correctedMeanR=float(np.average(b[observed],weights=both)),
                              removedComponentMeanNominalR=float(np.average(a[observed]-b[observed],weights=both)))
            results.append(result)
        selected=[x for x in results if x['complete']]
        differences=[x['removedComponentMeanNominalR'] for x in selected]
        fields[field]=dict(shape=[w,h],usableBeams=len(selected),usableRegions=sorted({x['region'] for x in selected}),
                           relativeRemovedComponentSpanR=max(differences)-min(differences) if len(differences)>1 else None,
                           beamCoverage=results)

regions={}
for target in ('IC1805','IC1396'):
    all_=[(field,b) for field,d in fields.items() for b in d['beamCoverage'] if b['region']==target]
    usable={tuple(b['beam']) for _,b in all_ if b['complete']}
    any_overlap={tuple(b['beam']) for _,b in all_ if b['coverage']>0}
    regions[target]=dict(frozenBeams=len({tuple(b['beam']) for _,b in all_}),anyPairedCoverage=len(any_overlap),
                         qualifyingPairedCoverage=len(usable),qualifiedIds=[list(x) for x in sorted(usable)])
report=dict(schema='BKL046_VTSS_REMOVED_COMPONENT_COVERAGE_RESULT_V1',protocolSha256=sha256(praw).hexdigest(),
            receiptSha256=sha256(rraw).hexdigest(),regions=regions,fields=fields,
            absoluteContinuumCalibrated=False,continuumAppliedToMdw=False,scientificClosures=0)
with Path(sys.argv[2]).open('xb') as f:
    f.write((json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps(dict(regions=regions,fields={k:{x:v for x,v in r.items() if x!='beamCoverage'} for k,r in fields.items()})))
