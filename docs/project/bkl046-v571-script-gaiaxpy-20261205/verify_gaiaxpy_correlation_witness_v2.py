from pathlib import Path
import hashlib,json,math,sys
import numpy as np
D=Path(sys.argv[1]);synthetic=json.loads((D/'Studio-GaiaXPy-campionamento-contratti-v1.json').read_text())
real=np.load(D/'Matrici-GaiaXPy-campionamento-reale-v1.npz',allow_pickle=False)
witnesses=[]
replay=len(sys.argv)>2 and sys.argv[2]=='--replay'
for name,raw in ([] if replay else [('artificial3',np.array(synthetic['sourceMergeCovariance'])),('candidate343',real['pinnedSourceCovariance'])]):
    n=len(raw);lower=np.eye(n)
    # Independent scalar normalization and explicit lower-triangle mirroring.
    for i in range(n):
        for j in range(i):lower[i,j]=lower[j,i]=float(raw[i,j])/math.sqrt(float(raw[i,i])*float(raw[j,j]))
    eigen,vectors=np.linalg.eigh(lower);v=vectors[:,0]
    norm=math.fsum(float(x)**2 for x in v);assert abs(norm-1)<1e-12
    q=math.fsum(float(v[i])*float(lower[i,j])*float(v[j]) for i in range(n) for j in range(n))
    assert q < -1e-8, (name,q)
    witnesses.append({'case':name,'unitVector':v.tolist(),'unitNormSquared':norm,'negativeQuadraticForm':q,
                      'negativeVarianceCertificateForPackedCorrelation':True,'vectorSelection':'NumPy eigh; certificate independently evaluated with scalar math.fsum.'})
result={'status':'PASS_NEGATIVE_QUADRATIC_CERTIFICATES_NOT_PHYSICAL_VALIDATION','witnesses':witnesses,
        'interpretation':'A symmetric matrix of bounded pairwise correlations can still fail positive semidefiniteness. These witnesses prove this for the recorded source-path controls; no regularization or full package/file output claim.',
        'nativeCallsAdded':0,'scientificAdmission':False,'verifierSha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
if len(sys.argv)>2 and sys.argv[2]=='--replay':
    saved=json.loads((D/'Verifica-indipendente-correlazioni-uscita-v1.json').read_text())
    # Stored witnesses are checked without repeating eigensolver selection.
    assert len(saved['witnesses'])==2
    for item,(name,raw) in zip(saved['witnesses'],[('artificial3',np.array(synthetic['sourceMergeCovariance'])),('candidate343',real['pinnedSourceCovariance'])]):
        v=item['unitVector'];n=len(v);q=math.fsum(float(v[i])*float(v[j])*(1. if i==j else float(raw[max(i,j),min(i,j)])/math.sqrt(float(raw[i,i])*float(raw[j,j]))) for i in range(n) for j in range(n))
        assert q < -1e-8 and math.isclose(q,item['negativeQuadraticForm'],rel_tol=1e-12,abs_tol=1e-14)
    print(json.dumps({'status':'PASS_OFFLINE_STORED_WITNESSES','certificates':2,'scientificAdmission':False}))
else:
    with (D/'Verifica-indipendente-correlazioni-uscita-v1.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps({'status':result['status'],'negativeQuadraticForms':[x['negativeQuadraticForm'] for x in witnesses],'scientificAdmission':False}))
