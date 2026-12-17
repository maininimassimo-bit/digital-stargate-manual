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
for i,j in combinations(range(4),2):
    target,tg=a[i]
    other,ot=a[j]
    mask=tg[yk,xk].copy()
    for di in range(-2,4):
        for dj in range(-2,4):
            mask &= ot[yk+dj,xk+di]
    base=dict(poses=[i+1,j+1],archives=[manifest[i]['id'],manifest[j]['id']])
    if any((mask & (tiles==k)).sum()<p['minimumPixelsPerSplit'] for k in (0,1)):
        rows.append(dict(**base,status='INSUFFICIENT_FIXED_SUPPORT'));continue
    for channel in p['channels']:
        subsets=[]
        for k in (0,1):
            matched=mask&(tiles==k)
            x,y=xk[matched],yk[matched]
            t=normalize(target[channel,y,x])
            subsets.append((x,y,t))
        def evaluate(s,dx,dy):
            x,y,t=s
            value=normalize(interp(other[channel],x+dx,y+dy))
            return float(np.sum(t*value))
        scores={(float(dx),float(dy)):evaluate(subsets[0],dx,dy) for dx in grid for dy in grid}
        best=max(scores,key=scores.get)
        best_h=max(scores,key=lambda shift:evaluate(subsets[1],*shift))
        rows.append(dict(**base,channel=channel,comparison='ARCHIVAL_CONTROLS',fitPixels=len(subsets[0][0]),
                         holdoutPixels=len(subsets[1][0]),fitOffsetPixels=best,holdoutBestOffsetPixels=best_h,
                         shiftAtSearchBoundary=any(abs(x)==p['windowPixels'] for x in best),
                         fitCorrelationBefore=scores[0.,0.],fitCorrelationAfter=scores[best],
                         holdoutCorrelationBefore=evaluate(subsets[1],0.,0.),holdoutCorrelationAfter=evaluate(subsets[1],*best)))
r=dict(schema='BKL046_A826_HISTORICAL_RESAMPLED_REGISTRATION_DIAGNOSTIC_V1',protocolSha256=sha(raw),
       archivedExtractorSha256=sha(s),historicalWavelengthsAngstrom=[float(ns['grid'][k]) for k in p['channels']],
       records=rows,nativePixelRegistrationInferred=False,scientificClosuresAdded=0)
b=(json.dumps(r,indent=2,allow_nan=False)+'\n').encode()
with dest.open('xb') as f:f.write(b)
print(sha(b),len(rows),flush=True)