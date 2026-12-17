from csv import DictReader
from hashlib import file_digest,sha256
from html import unescape
from io import BytesIO
import json
from math import acos,sqrt,pi
from pathlib import Path
import re
import sys
from zipfile import ZipFile

base=Path(__file__).parent
wham=Path('O:/BKL046-WHAM-velocita-IC1805-IC1396-v1')
mdw=Path('O:/BKL046-MDW-passabanda-v1')
raw=(base/'protocollo.json').read_bytes()
digest=sha256(raw).hexdigest()
assert digest=='2edc8dc45d215fa299b9f843a540a7c2fa2ed6bc7dc5d76018866950e8e08419'
p=json.loads(raw)
sys.path.insert(0,sys.argv[1])
import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits

def h(raw):
    return sha256(raw).hexdigest()
source=(base/'madsen-source.html').read_bytes()
assert h(source)=='0ea9db54c0393eefbea0d9d55492fee9c6787d2c1c6671c767b8a23a4f2b9023'
html=source.decode('utf-8')
for table,expected in [('S10.T1.2',('134.7','+0.9','-46','3.13','2800','50')),('S10.T2.2',('0.20','0.01'))]:
    match=re.search(rf'<table id="{table}".*?</table>',html,re.S)
    row,=[x for x in re.findall(r'<tr[^>]*>.*?</tr>',match[0],re.S) if '>W4<' in x]
    text=unescape(re.sub(r'<[^>]+>',' ',row))
    assert all(token in text for token in expected)

def archive(directory,pin):
    raw=(directory/(directory.name+'.zip')).read_bytes()
    assert h(raw)==pin
    return ZipFile(BytesIO(raw))
with archive(wham,p['frozenWHAMArchiveSha256']) as z:
    positions={tuple(r['id']):dict(region=field,publishedR=r['rawIntensityR']) for field,group in json.loads(z.read('riscontro.json'))['regions'].items() for r in group['pointings']}
assert len(positions)==29
with archive(mdw,p['passbandArchiveSha256']) as z:
    curve=json.loads(z.read('protocollo.json'))
    curve_input=z.read('curva-pixel.csv')
    assert h(curve_input)==json.loads(z.read('riscontro.json'))['rasterSamplesSha256']

w4=p['w4']
w4coord=SkyCoord(l=w4['galactic'][0]*u.deg,b=w4['galactic'][1]*u.deg,frame='galactic')
r=p['beamRadiusDeg']
def overlap(dist):
    # Circular-aperture proxy on a local tangent plane.
    return 0 if dist>=2*r else (2*r*r*acos(dist/(2*r))-dist*sqrt(4*r*r-dist*dist)/2)/(pi*r*r)

image=wham/'wham-kinematics.fits'
with image.open('rb') as f:
    assert file_digest(f,'sha256').hexdigest()==p['kinematicsSha256']
with fits.open(image,memmap=True) as hd:
    for row in hd['WHAM_SS'].data:
        ident=int(row['BLOCK']),int(row['POINTING'])
        if ident not in positions:
            continue
        old=positions[ident]
        assert row['INTEN']==old['publishedR'] and not row['STAR']
        gal=[float(row['GAL-LON']),float(row['GAL-LAT'])]
        sky=SkyCoord(l=gal[0]*u.deg,b=gal[1]*u.deg,frame='galactic')
        d=float(sky.separation(w4coord).deg)
        old.update(id=list(ident),galactic=gal,separationDeg=d,nominalBeamOverlap=overlap(d),
                   centerMatched=d<=p['centerMatchToleranceDeg'])
assert all('id' in x for x in positions.values())
ordered=sorted(positions.values(),key=lambda z:z['separationDeg'])
xy=np.asarray([[float(line['pixelX']),float(line['pixelY'])] for line in DictReader(curve_input.decode('utf-8').splitlines())])
xt,yt=(np.asarray(curve[k]) for k in ('xTicks','yTicks'))
axis=np.polyval(np.polyfit(xt[:,0],xt[:,1],1),xy[:,0])
trans=np.clip(np.polyval(np.polyfit(yt[:,0],yt[:,1],1),xy[:,1])/100,0,1)
values=curve['airWavelengthNm']
# Convert the published energy-line ratio to photons, whose transmission is modeled.
av=w4['visualExtinctionMag']
y=1000/values['Halpha']-1.82
a=np.polynomial.polynomial.polyval(y,[1,.17699,-.50447,-.02427,.72085,.01979,-.77530,.32999])
b=np.polynomial.polynomial.polyval(y,[0,1.41338,2.28305,1.07233,-5.38434,-.62251,5.30260,-2.09002])
ha_atten=float((a+b/w4['extinctionRv'])*av)
observed_w4=w4['haRayleigh']*10**(-ha_atten/2.5)
# The authors' differential correction is exp(-.003 A_V) from observed to intrinsic.
uncorrection=float(np.exp(-w4['niiRatioExtinctionExponentPerAv']*av))
phot_ratio=w4['nii6583EnergyRatio']*uncorrection*values['NII6583']/values['Halpha']
unc_ratio=w4['statisticalRatioError']*uncorrection*values['NII6583']/values['Halpha']
sim=[]
for shift in curve['bandCenterStressNm']:
    for delta in curve['velocityFrameStressKmS']:
        fractions={k:float(np.interp(nm*(1+(w4['velocityKmS']+delta)/299792.458)-shift,axis,trans)) for k,nm in values.items()}
        factor=(fractions['NII6548']/3+fractions['NII6583'])/fractions['Halpha']
        sim.append(dict(bandCenterShiftNm=shift,frameShiftKmS=delta,relativeToHalpha=phot_ratio*factor,
                        ratioStatisticalOnly=unc_ratio*factor,transmission=fractions))
nominal,=[x for x in sim if x['frameShiftKmS']==x['bandCenterShiftNm']==0]
report=dict(schema='BKL046_W4_NII_BEAM_COVERAGE_RESULT_V1',protocolSha256=digest,sourceHtmlSha256=h(source),
            frozenWhamPointings=len(ordered),centerMatches=sum(x['centerMatched'] for x in ordered),
            beamOverlaps=sum(x['nominalBeamOverlap']>0 for x in ordered),closest=ordered[0],pointings=ordered,
            w4NominalNiiRelativeToHalpha=nominal['relativeToHalpha'],w4StatisticalOnly=nominal['ratioStatisticalOnly'],
            w4ScenarioRange=[min(x['relativeToHalpha'] for x in sim),max(x['relativeToHalpha'] for x in sim)],
            w4HalphaAttenuationMag=ha_atten,w4InferredObservedR=observed_w4,closestOverW4Observed=ordered[0]['publishedR']/observed_w4,w4Scenarios=sim,measuredCorrectionToFrozenWhamApplied=False,scientificClosures=0)
with Path(sys.argv[2]).open('xb') as f:
    f.write((json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
print(json.dumps({k:v for k,v in report.items() if k not in ('pointings','w4Scenarios')}))
