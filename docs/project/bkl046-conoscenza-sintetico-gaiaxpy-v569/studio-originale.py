from pathlib import Path
import ast, hashlib, json, urllib.request
import numpy as np

ROOT=Path(__file__).resolve().parent.parent
D=ROOT/'work'/'gaiaxpy-sampling-contract-v1'
D.mkdir(exist_ok=False)
COMMIT='349e9a435d81de50b4c09bc4afb14548acc2c9ac'
def write(name,data):
    with (D/name).open('x',encoding='utf-8') as f: json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
sources={}
for name in ['sampled_spectrum','absolute_sampled_spectrum','calibration_absolute_sampled_spectrum']:
    url=f'https://raw.githubusercontent.com/gaia-dpci/GaiaXPy/{COMMIT}/src/gaiaxpy/spectrum/{name}.py'
    data=urllib.request.urlopen(url,timeout=60).read()
    filename=f'Source-GaiaXPy-{name}-pinned-v1.py'
    with (D/filename).open('xb') as f:f.write(data)
    sources[name]={'url':url,'file':filename,'sha256':hashlib.sha256(data).hexdigest()}
write('Protocollo-GaiaXPy-campionamento-contratti-v1.json',{
    'commit':COMMIT,'sources':sources,'frozenBeforeNumericExecution':True,
    'controls':'Deterministic artificial 2 coefficients x 3 samples per band; positive definite correlation, unequal standard deviations and nonconstant overlap weights.',
    'tolerance':{'rtol':1e-12,'atol':1e-14},
    'questions':['Does downstream stdev cancel coefficient normalisation in marginal errors?','Does exported covariance agree with squared marginal errors and symmetry?'],
    'limits':['No real basis/model files used.','No comparison with ESA sampled flux or NGSL.','No native PixInsight execution or scientific admission.','Cross-band independence is a conditional algebraic assumption.']})
tree=ast.parse((D/sources['sampled_spectrum']['file']).read_text())
cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='SampledSpectrum')
env={'np':np,'ndarray':np.ndarray,'nan':np.nan}
for name in ['_sample_flux','_sample_error','_sample_covariance']:
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name)
    fn.decorator_list=[]
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),sources['sampled_spectrum']['file'],'exec'),env)
tree=ast.parse((D/sources['calibration_absolute_sampled_spectrum']['file']).read_text())
cls=next(n for n in tree.body if isinstance(n,ast.ClassDef))
fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='__merge_output')
fn.decorator_list=[]
class Bands:bp='bp';rp='rp'
env['BANDS']=Bands
exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),sources['calibration_absolute_sampled_spectrum']['file'],'exec'),env)
corr=np.array([[1.,.3],[.3,1.]])
design=np.array([[1.,2.,.5],[.1,.4,1.]])
merge={'bp':np.array([1.,.4,0.]),'rp':np.array([0.,.6,1.])}
split={};bands=[]
for band,stdev,errors,coeff in [('bp',1.0600582,[2.,3.],[4.,1.]),('rp',1.2928017,[1.5,2.5],[2.,3.])]:
    errors=np.array(errors);coeff=np.array(coeff)
    normalized=np.diag(errors/stdev)@corr@np.diag(errors/stdev)
    unscaled=np.diag(errors)@corr@np.diag(errors)
    sampled_error=env['_sample_error'](normalized,design,stdev)
    physical_conditional=design.T@unscaled@design
    np.testing.assert_allclose(sampled_error**2,np.diag(physical_conditional),rtol=1e-12,atol=1e-14)
    split[band]={'flux':env['_sample_flux'](coeff,design),'error':sampled_error,'cov':env['_sample_covariance'](normalized,design)}
    bands.append({'band':band,'standardDeviation':stdev,'normalisationCancelsInMarginalVariance':True,
                  'exportedWithinBandCovarianceDiagonalToErrorSquaredRatio':(np.diag(split[band]['cov'])/sampled_error**2).tolist()})
class Result:pass
result=Result()
env['__merge_output'](result,split,merge,True)
conditional=sum((merge[b][:,None]*merge[b][None,:])*(split[b]['cov']*s*s) for b,s in [('bp',1.0600582),('rp',1.2928017)])
np.testing.assert_allclose(np.diag(conditional),result.error**2,rtol=1e-12,atol=1e-14)
asym=float(np.max(np.abs(result.covariance-result.covariance.T)))
assert asym>1e-8
diagdiff=float(np.max(np.abs(np.diag(result.covariance)-result.error**2)))
assert diagdiff>1e-8
write('Studio-GaiaXPy-campionamento-contratti-v1.json',{
    'status':'PINNED_SOURCE_SYNTHETIC_CONTRACT_CHECK_NOT_SCIENTIFIC_VALIDATION',
    'bands':bands,'sourceMergeCovariance':result.covariance.tolist(),
    'sourceMarginalErrorsSquared':(result.error**2).tolist(),
    'conditionalLinearPropagationCovariance':conditional.tolist(),
    'sourceCovarianceMaximumAsymmetry':asym,'sourceCovarianceDiagonalErrorSquaredMaxDifference':diagdiff,
    'interpretation':['Standard deviation is reapplied by _sample_error; coefficient normalization alone does not imply reduced final marginal variance.',
    'Pinned with_correlation=True merge uses one-dimensional weights broadcast onto columns, not a weight on both covariance axes.',
    'For this artificial control exported covariance is asymmetric and its diagonal differs from squared exported errors.',
    'This is a version-specific source-path finding, not a statement about ESA sampled products, all GaiaXPy releases or native PixInsight.'],
    'realCatalogPropagationTested':False,'scientificAdmission':False,'nativeCallsAdded':0})
write('Manifest-prove-GaiaXPy-campionamento-v1.json',{'files':[{'name':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(D.iterdir()) if p.is_file()], 'replaySource':str(Path(__file__)), 'sourceSha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
print(json.dumps({'folder':str(D),'asymmetry':asym,'diagonalDifference':diagdiff,'scientificAdmission':False}))
