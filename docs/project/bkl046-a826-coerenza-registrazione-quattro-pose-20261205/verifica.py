from itertools import combinations
import hashlib,json,sys
from pathlib import Path
import numpy as np
edges=list(combinations(range(1,5),2))
cycles=list(combinations(range(1,5),3))
source=Path(sys.argv[1]).read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(source)=='b005b1a46b670b4b5861ad689e10f778139762e8e8c21df11a98501fe574db11'
j=json.loads(source)
rows={(tuple(x['poses']),x['channel']):x['estimators'] for x in j['records']}
assert set(rows)=={(edge,ch) for edge in edges for ch in (0,4)}
A=np.zeros((len(edges),4))
for k,(i,j) in enumerate(edges):A[k,i-1],A[k,j-1]=-1,1
reduced=A[:,1:]
archive={}
for method in ('anchored','symmetric'):
    for ch in (0,4):
        for label in ('fitPixels','holdoutOptimumPixels'):
            b=np.array([rows[(edge,ch)][method][label] for edge in edges])
            x,_,rank,_=np.linalg.lstsq(reduced,b,rcond=None)
            assert rank==3
            closing=[b[edges.index((i,j))]+b[edges.index((j,k))]-b[edges.index((i,k))] for i,j,k in cycles]
            archive[(method,ch,label)]=(b,x,np.asarray(closing))
def norms(x):
    return np.linalg.norm(x,axis=1)
checks=[]
for (method,ch,label),(b,x,closing) in archive.items():
    use_other='holdoutOptimumPixels' if label=='fitPixels' else 'fitPixels'
    held=archive[(method,ch,use_other)][0]
    other_ch=archive[(method,4-ch,label)][0]
    predicted=reduced@x
    checks.append(dict(method=method,channel=ch,fitSplit=label,
                       offsetsFromPose01Pixels=np.vstack([np.zeros((1,2)),x]).tolist(),
                       triangleClosuresPixels=closing.tolist(),maxTriangleClosurePixels=float(norms(closing).max()),
                       maxResidualOnSameSplitPixels=float(norms(b-predicted).max()),
                       maxResidualOnOtherSplitPixels=float(norms(held-predicted).max()),
                       maxResidualOnOtherWavelengthPixels=float(norms(other_ch-predicted).max())))
r=dict(schema='BKL046_A826_RELATIVE_REGISTRATION_GRAPH_CLOSURE_V1',sourceSha256=sha(source),
       pairwiseEdgesPerFit=6,triangleChecksPerFit=4,gauge='pose01 fixed to zero',
       fit='ordinary least squares for a common translation per pose; diagnostic only',
       checks=checks,nativeRegistrationAuthorized=False,scientificClosuresAdded=0)
b=(json.dumps(r,indent=2,allow_nan=False)+'\n').encode()
p=Path(sys.argv[2])
with p.open('xb') as f:f.write(b)
assert p.read_bytes()==b
for x in checks:
 print(*(x[k] for k in ('method','channel','fitSplit','maxTriangleClosurePixels','maxResidualOnOtherSplitPixels','maxResidualOnOtherWavelengthPixels')))
print(sha(b))