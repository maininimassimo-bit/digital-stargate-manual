from csv import DictReader
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

base=Path(__file__).parent
wham=Path('O:/BKL046-WHAM-velocita-IC1805-IC1396-v1')
p_raw=(base/'protocollo.json').read_bytes()
p=json.loads(p_raw)
p_sha=sha256(p_raw).hexdigest()
assert p_sha=='bbcba2db31c7037726d81d9c53baf5c924f808525daa8de35c86f8d32e341b64'
sys.path.insert(0,sys.argv[1])
import numpy as np
from astropy.io import fits

image=(base/'astrodon_halpha.png').read_bytes()
assert sha256(image).hexdigest()==p['figureSha256']
raster=(base/'curva-pixel.csv').read_bytes()
pixels=list(DictReader(raster.decode('utf-8-sig').splitlines()))
coords=np.asarray([[float(d[k]) for k in ('pixelX','pixelY')] for d in pixels])
assert len(coords)>=640 and np.max(np.diff(coords[:,0]))<=5
bx,by=(np.asarray(p[label]) for label in ('xTicks','yTicks'))
lx,ly=(np.polyfit(t[:,0],t[:,1],1) for t in (bx,by))
wave=np.polyval(lx,coords[:,0])
filter_value=np.clip(np.polyval(ly,coords[:,1])/100,0,1)
peak=float(np.max(filter_value))
half=0.5*peak
left=int(np.argmax(filter_value>=half))
right=len(filter_value)-1-int(np.argmax(filter_value[::-1]>=half))
width=float(np.interp(half,filter_value[right:right+2][::-1],wave[right:right+2][::-1])
            -np.interp(half,filter_value[left-1:left+1],wave[left-1:left+1]))
assert 2.5<width<3.5

def filter_at(wavelength_nm,shift_nm):
    query=wavelength_nm-shift_nm
    assert np.min(query)>=wave[0] and np.max(query)<=wave[-1]
    return np.interp(query,wave,filter_value)

lines=p['airWavelengthNm']
rest={k:float(filter_at(v,0)) for k,v in lines.items()}
arch=(wham/(wham.name+'.zip')).read_bytes()
assert sha256(arch).hexdigest()==p['spectralComparisonArchiveSha256']
with ZipFile(BytesIO(arch)) as z:
    matched=json.loads(z.read('riscontro.json'))['regions']
targets={tuple(r['id']):f for f,data in matched.items() for r in data['pointings'] if r['windows']['60']['status']=='MEASURED'}
assert len(targets)==29
fits_path=wham/'wham-kinematics.fits'
with fits_path.open('rb') as f:
    assert file_digest(f,'sha256').hexdigest()==p['kinematicsSha256']

def evaluate(row):
    v,data,var=(row[x].astype(float) for x in ('VELOCITY','DATA','VARIANCE'))
    take=np.isfinite(v)&np.isfinite(data)&np.isfinite(var)&(var>0)
    v,data=v[take],data[take]
    sort=np.argsort(v)
    v,data=v[sort],data[sort]
    lim=p['maxVelocityKmS']
    axis=np.concatenate(([-lim],v[np.abs(v)<lim],[lim]))
    assert v[0]<=-lim and v[-1]>=lim and np.max(np.diff(axis))<=4
    d=np.maximum(np.interp(axis,v,data),0)
    total=float(np.trapezoid(d,axis))
    assert total>0
    scores=[]
    for band in p['bandCenterStressNm']:
        for frame in p['velocityFrameStressKmS']:
            estimate={}
            for name,rest_nm in lines.items():
                spectra=filter_at(rest_nm*(1+(axis+frame)/299792.458),band)
                estimate[name]=float(np.trapezoid(d*spectra,axis)/total)
            ratio=(estimate['NII6548']/3+estimate['NII6583'])/estimate['Halpha']
            scores.append(dict(centerShiftNm=band,effectiveFrameShiftKmS=frame,
                               transmissions=estimate,relativeNiiPer6583ToHalpha=ratio))
    return scores

with fits.open(fits_path,memmap=True) as h:
    details=[]
    for row in h['WHAM_SS'].data:
        ident=int(row['BLOCK']),int(row['POINTING'])
        if ident in targets:
            assert not row['STAR'] and row['ERROR']>0
            details.append(dict(id=list(ident),region=targets[ident],scenarios=evaluate(row)))
assert len(details)==29 and len({tuple(r['id']) for r in details})==29
all_scores=[v for r in details for v in r['scenarios']]
nominal=[v for v in all_scores if v['centerShiftNm']==v['effectiveFrameShiftKmS']==0]
summary={}
for name,scores in [('nominal',nominal),('stress',all_scores)]:
    component=[v['relativeNiiPer6583ToHalpha'] for v in scores]
    halpha=[v['transmissions']['Halpha'] for v in scores]
    summary[name]=dict(relativeNiiCoefficient=[min(component),max(component)],halphaTransmission=[min(halpha),max(halpha)])
report=dict(schema='BKL046_MDW_NOMINAL_PASSBAND_RESULT_V1',protocolSha256=p_sha,rasterSamplesSha256=sha256(raster).hexdigest(),
           figurePoints=len(pixels),peak=peak,fwhmNm=width,restFrame=rest,spectra=len(details),
           summary=summary,pointings=details,actualSystemThroughputMeasured=False,actualNiiRatioMeasured=False,scientificClosures=0)
with Path(sys.argv[2]).open('xb') as f:
    f.write((json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps({k:v for k,v in report.items() if k!='pointings'}))
