from itertools import combinations
import hashlib,json,sys
from pathlib import Path
import numpy as np
root,runtime,dest=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
raw=(dest.parent/'protocollo.json').read_bytes()
p=json.loads(raw)
source=root/'BKL046-30Dor-A826-OH-campo-appaiato-20261204'/'verifica.py'
s=source.read_bytes()
assert sha(s)=='86f0929f57105dd9e5131e246ca6e66cd18141bdf6b808bbe5a71969097cf307'
prefix=s.decode().split('\ndef inner(',1)[0].replace('root,runtime,output=map(Path,sys.argv[1:])','root,runtime,output=paths')
ns={'paths':(root,runtime,dest)}
exec(compile(prefix,str(source),'exec'),ns)
a=ns['cubes']['bilinear']
manifest=ns['manifest']
n,m=a[0][1].shape
yk,xk=np.mgrid[:n-6,:m-6]+3
grid=np.linspace(-p['windowPixels'],p['windowPixels'],round(2*p['windowPixels']/p['stepPixels'])+1)
tiles=(yk//32+xk//32)%2
rows=[]
def interp(img,x,y):
    i,j=np.floor(x).astype(int),np.floor(y).astype(int)
    a,b=x-i,y-j
    return ((1-a)*(1-b)*img[j,i]+a*(1-b)*img[j,i+1]+(1-a)*b*img[j+1,i]+a*b*img[j+1,i+1])
def normalize(data):
    data=np.sign(data)*np.log1p(np.abs(data))
    data=data-data.mean()
    return data/np.linalg.norm(data)

methods=('anchored','symmetric')
for i,j in combinations(range(4),2):
    target,tg=a[i]
    other,ot=a[j]
    mask=tg[yk,xk].copy()
    for di in range(-2,4):
        for dj in range(-2,4):
            mask &= ot[yk+dj,xk+di] & tg[yk+dj,xk+di]
    base=dict(poses=[i+1,j+1],archives=[manifest[i]['id'],manifest[j]['id']])
    subsets=[]
    for k in (0,1):
        sel=mask&(tiles==k)
        x,y=xk[sel],yk[sel]
        assert len(x)>=p['minimumPixelsPerSplit']
        subsets.append((x,y))
    for channel in p['channels']:
        def scores(subset,method,dx,dy):
            x,y=subset
            half=0.5 if method=='symmetric' else 0.
            ref=target[channel,y,x] if not half else interp(target[channel],x-half*dx,y-half*dy)
            moving=interp(other[channel],x+(1-half)*dx,y+(1-half)*dy)
            return float(np.sum(normalize(ref)*normalize(moving)))
        def best(subset,method):
            options={(float(dx),float(dy)):scores(subset,method,dx,dy) for dx in grid for dy in grid}
            return max(options,key=options.get)
        methods_out={}
        for method in methods:
            fit=best(subsets[0],method)
            held=best(subsets[1],method)
            before=scores(subsets[1],method,0.,0.)
            after=scores(subsets[1],method,*fit)
            methods_out[method]=dict(fitPixels=fit,holdoutOptimumPixels=held,
                                     holdoutCorrelationBefore=before,holdoutCorrelationAfter=after,
                                     fitHoldoutDisagreementPixels=float(np.linalg.norm(np.array(fit)-held)))
        rows.append(dict(**base,channel=channel,comparison='ARCHIVAL_CONTROLS',fitPixels=len(subsets[0][0]),
                         holdoutPixels=len(subsets[1][0]),estimators=methods_out))
assert len(rows)==12
summary={}
for method in methods:
    result=[row['estimators'][method] for row in rows]
    drift=[r['fitHoldoutDisagreementPixels'] for r in result]
    gains=[r['holdoutCorrelationAfter']-r['holdoutCorrelationBefore'] for r in result]
    summary[method]=dict(maxFitHoldoutDisagreementPixels=max(drift),fitsWithinHalfPixelOfHoldout=sum(x<=0.5 for x in drift),
                         holdoutCorrelationImproved=sum(x>0 for x in gains),holdoutCorrelationGainRange=[min(gains),max(gains)])
r=dict(schema='BKL046_A826_HISTORICAL_RESAMPLED_REGISTRATION_SYMMETRIC_V1',protocolSha256=sha(raw),
       archivedExtractorSha256=sha(s),historicalWavelengthsAngstrom=[float(ns['grid'][k]) for k in p['channels']],
       summary=summary,records=rows,nativePixelRegistrationInferred=False,scientificClosuresAdded=0)
b=(json.dumps(r,indent=2,allow_nan=False)+'\n').encode()
with dest.open('xb') as f:f.write(b)
print(sha(b),json.dumps(summary),flush=True)
