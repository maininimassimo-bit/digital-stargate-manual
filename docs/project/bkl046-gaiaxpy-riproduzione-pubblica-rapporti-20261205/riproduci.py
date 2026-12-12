import hashlib
from io import BytesIO
import itertools
import json
from pathlib import Path
import sys

import numpy as np

def sha(data):
    return hashlib.sha256(data).hexdigest()

protocol_raw=Path(sys.argv[1]).read_bytes()
p=json.loads(protocol_raw)
raw=Path(sys.argv[2]).read_bytes()
assert sha(raw)==p['matrixSha256']
prior_raw=Path(sys.argv[3]).read_bytes()
assert sha(prior_raw)=='3e33a8ee033e08811e6ea0f49686ea27fb939df68cc417eedc7b52253a7e1f28'
prior=json.loads(prior_raw)
historical={(row['centerNm'],row['widthNm']):row for row in prior['hypotheticalBandDiagnostics']}
with np.load(BytesIO(raw),allow_pickle=False) as z:
    g=z['gridNm']
    f=z['predictedFlux']
    cov=z['conditionalCovariance']
assert g.shape==f.shape==(343,) and cov.shape==(343,343)
assert all(np.isfinite(v).all() for v in (g,f,cov)) and np.all(np.diff(g)>0)
sym=(cov+cov.T)/2
nodes,w=np.polynomial.legendre.leggauss(3)

def band(center,width):
    left=np.maximum(g[:-1],center-width/2)
    right=np.minimum(g[1:],center+width/2)
    half=np.maximum(right-left,0)/2
    x=(left+right)[:,None]/2+half[:,None]*nodes
    weight=half[:,None]*w*x
    fraction=(x-g[:-1,None])/np.diff(g)[:,None]
    v=np.zeros(g.size)
    v[:-1]=np.sum(weight*(1-fraction),axis=1)
    v[1:]+=np.sum(weight*fraction,axis=1)
    return v

def close(a,b,tol):
    return bool(np.isclose(a,b,rtol=tol,atol=0))

keys=list(itertools.product(p['centersNm'],p['widthsNm']))
weights={k:band(*k) for k in keys}
assert set(historical)==set(weights)
for k,v in weights.items():
    expected=historical[k]
    tol=p['historicalBandAgreementTolerance']
    assert close(v@f,expected['integral'],tol)
    assert close(v@sym@v,expected['conditionalFormalVariance'],tol)
    assert close((v*v)@np.diag(sym),expected['diagonalOnlyVariance'],tol)

rows=[]
for width,(num,den) in itertools.product(p['widthsNm'],p['ratios']):
    u,v=weights[(num,width)],weights[(den,width)]
    a,b=float(u@f),float(v@f)
    assert a>0 and b>0
    j=np.array([1/b,-a/b**2])
    w2=np.stack([u,v])
    mapped=w2@sym@w2.T
    grad=j@w2
    full=float(grad@sym@grad)
    formed=float(j@mapped@j)
    omit_cross=float((j*j)@np.diag(mapped))
    sample_diag=float((grad*grad)@np.diag(sym))
    assert min(full,formed,omit_cross,sample_diag)>0
    assert close(full,formed,p['relativeAgreementTolerance'])
    rows.append(dict(widthNm=width,numeratorNm=num,denominatorNm=den,ratio=a/b,
                     bandCorrelation=float(mapped[0,1]/np.sqrt(mapped[0,0]*mapped[1,1])),
                     relativeFormalSigma=float(np.sqrt(full)/(a/b)),
                     sigmaFullToIndependentBand=float(np.sqrt(full/omit_cross)),
                     sigmaFullToIndependentSamples=float(np.sqrt(full/sample_diag))))
r=dict(schema='BKL046_GAIAXPY_CONDITIONAL_BAND_RATIO_V1',protocolSha256=sha(protocol_raw),
       matrixSha256=sha(raw),historicalBandReceiptSha256=sha(prior_raw),historicalBandsMatched=len(keys),
       ratios=rows,systematicsIncluded=False,physicalPassbandsMeasured=False,
       basisCompatibilityProved=False,independentSourceCount=0,scientificClosuresAdded=0)
output=Path(sys.argv[4])
with output.open('xb') as f:f.write((json.dumps(r,indent=2)+'\n').encode())
print(json.dumps(r))