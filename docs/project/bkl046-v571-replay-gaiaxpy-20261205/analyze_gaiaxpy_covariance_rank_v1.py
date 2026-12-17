from pathlib import Path
import hashlib,json,sys
import numpy as np
D=Path(sys.argv[1]);p=json.loads((D/'Protocollo-GaiaXPy-rango-covarianza-v1.json').read_text())
source=Path(sys.argv[2]) if len(sys.argv)>2 else Path(p['input'])
assert hashlib.sha256(source.read_bytes()).hexdigest()==p['inputSha256']
with np.load(source,allow_pickle=False) as data:c=data['conditionalCovariance'].copy()
eigen=np.linalg.eigvalsh((c+c.T)/2);scale=float(np.max(np.abs(eigen)));tol=p['relativeEigenvalueTolerance']*scale
positive=int(np.count_nonzero(eigen>tol));negative=int(np.count_nonzero(eigen<-tol));nearzero=int(np.count_nonzero(np.abs(eigen)<=tol))
assert positive<=p['algebraicRankUpperBound'] and negative==0
result={'status':'FORMAL_COVARIANCE_RANK_DIAGNOSTIC_NOT_PHYSICAL_VALIDATION','samples':343,'algebraicRankUpperBound':110,
        'relativeEigenvalueTolerance':p['relativeEigenvalueTolerance'],'positiveEigenvaluesAboveTolerance':positive,
        'nearZeroEigenvalues':nearzero,'negativeEigenvaluesBelowTolerance':negative,
        'minimumEigenvalueRelativeToScale':float(eigen[0]/scale),
        'maximumOriginalAsymmetryRelativeToEntryScale':float(np.max(np.abs(c-c.T))/np.max(np.abs(c))),
        'fullInverseAdmitted':False,'systematicCovarianceAbsent':True,'scientificAdmission':False,'nativeCallsAdded':0}
if len(sys.argv)>3 and sys.argv[3]=='--replay':
    expected=json.loads((D/'Studio-GaiaXPy-rango-covarianza-v1.json').read_text());assert result==expected
else:
    with (D/'Studio-GaiaXPy-rango-covarianza-v1.json').open('x') as f:json.dump(result,f,indent=2)
print(json.dumps(result))
