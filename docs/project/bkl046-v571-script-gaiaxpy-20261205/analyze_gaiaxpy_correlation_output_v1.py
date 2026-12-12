from pathlib import Path
from types import SimpleNamespace
import ast,hashlib,json,sys
import numpy as np
D=Path(sys.argv[1]);p=json.loads((D/'Protocollo-GaiaXPy-correlazioni-uscita-v1.json').read_text())
for item in p['inputs']:assert hashlib.sha256((D/item['file']).read_bytes()).hexdigest()==item['sha256']
env={'np':np}
def load_function(file,name,classname=None):
    tree=ast.parse((D/file).read_text());nodes=tree.body
    if classname:nodes=next(n for n in nodes if isinstance(n,ast.ClassDef) and n.name==classname).body
    fn=next(n for n in nodes if isinstance(n,ast.FunctionDef) and n.name==name);fn.decorator_list=[]
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),file,'exec'),env)
load_function('Source-GaiaXPy-generic-functions-pinned-v1.py','correlation_from_covariance')
load_function('Source-GaiaXPy-spectrum-utils-pinned-v1.py','_list_to_array')
load_function('Source-GaiaXPy-absolute_sampled_spectrum-pinned-v1.py','spectrum_to_dict','AbsoluteSampledSpectrum')
cases=[]
synthetic=json.loads((D/'Studio-GaiaXPy-campionamento-contratti-v1.json').read_text())
real=np.load(D/'Matrici-GaiaXPy-campionamento-reale-v1.npz',allow_pickle=False)
for name,cov,error,physical in [('artificial3',np.array(synthetic['sourceMergeCovariance']),np.sqrt(synthetic['sourceMarginalErrorsSquared']),np.array(synthetic['conditionalLinearPropagationCovariance'])),('candidate343',real['pinnedSourceCovariance'],real['predictedError'],real['conditionalCovariance'])]:
    n=len(error);obj=SimpleNamespace(source_id='4458990005388621952' if n==343 else 'ARTIFICIAL',flux=np.zeros(n),error=error,covariance=cov)
    output=env['spectrum_to_dict'](obj,True);packed=output['correlation'];assert len(packed)==n*(n-1)//2
    corr=np.eye(n);pairs=np.tril_indices(n,k=-1);corr[pairs]=packed;corr[(pairs[1],pairs[0])]=packed
    assert np.array_equal(corr,corr.T)
    reconstructed=error[:,None]*corr*error[None,:]
    np.testing.assert_allclose(np.diag(reconstructed),error**2,rtol=1e-12,atol=0)
    eigen=np.linalg.eigvalsh(corr);scale=float(np.max(np.abs(eigen)));threshold=p['PSDRelativeTolerance']*scale
    cases.append({'case':name,'samples':n,'outputKeys':list(output),'packedCorrelationLength':len(packed),
                  'unpackedCorrelationExactlySymmetric':True,'reconstructedVarianceDiagonalMatchesOutputErrors':True,
                  'maximumAbsoluteOffDiagonalCorrelation':float(np.max(np.abs(packed))),
                  'offDiagonalCorrelationsOutsideUnitRange':int(np.count_nonzero(np.abs(packed)>1+p['correlationRangeTolerance'])),
                  'negativeCorrelationEigenvaluesBelowTolerance':int(np.count_nonzero(eigen<-threshold)),
                  'minimumCorrelationEigenvalueRelativeToScale':float(eigen[0]/scale),
                  'reconstructedCovarianceMaxDifferenceRelativeToPhysicalMaxEntry':float(np.max(np.abs(reconstructed-physical))/np.max(np.abs(physical)))})
result={'status':'PINNED_DICTIONARY_OUTPUT_PATH_DIAGNOSTIC_NOT_FULL_PACKAGE_OR_PHYSICAL_VALIDATION','cases':cases,
        'correction':'Earlier wording exported covariance is qualified: preceding diagnostics observed the stored internal covariance. The reviewed dictionary method returns a lower triangle of correlations; unpacking it is symmetric by construction, which alone does not establish PSD or agreement with formal linear propagation.',
        'limits':p['limits'],'scientificAdmission':False,'nativeCallsAdded':0}
if len(sys.argv)>2 and sys.argv[2]=='--replay':
    expected=json.loads((D/'Studio-GaiaXPy-correlazioni-uscita-v1.json').read_text());assert result==expected
else:
    with (D/'Studio-GaiaXPy-correlazioni-uscita-v1.json').open('x') as f:json.dump(result,f,indent=2)
print(json.dumps(result))
