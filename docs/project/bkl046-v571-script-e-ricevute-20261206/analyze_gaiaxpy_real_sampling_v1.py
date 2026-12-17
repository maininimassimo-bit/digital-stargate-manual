"""Offline, frozen model diagnostic. Does not execute the full GaiaXPy package."""
from pathlib import Path
from xml.etree import ElementTree as ET
import ast,hashlib,json,sys,zipfile
import numpy as np

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def votable(path):
    with zipfile.ZipFile(path) as z:
        names=[n for n in z.namelist() if n.lower().endswith(('.xml','.vot'))]
        assert len(names)==1,names
        root=ET.fromstring(z.read(names[0]))
    tag=lambda e:e.tag.split('}')[-1]
    table=next(e for e in root.iter() if tag(e)=='TABLE')
    fields=[e.attrib for e in table if tag(e)=='FIELD']
    rows=[[e.text or '' for e in row] for row in table.iter() if tag(row)=='TR']
    return fields,rows

def analyze(d):
    protocol=json.loads((d/'Protocollo-GaiaXPy-campionamento-reale-v1.json').read_text())
    for item in protocol['inputs']:assert sha(d/item['file'])==item['sha256'],item['file']
    f,rows=votable(d/'Source-ESA-XP_CONTINUOUS-4458990005388621952-v1.zip')
    assert len(rows)==1
    row=dict(zip([x['name'] for x in f],rows[0]))
    assert row['source_id']==protocol['sourceId']
    sf,srows=votable(d/'Source-ESA-XP_SAMPLED-4458990005388621952-v1.zip')
    samples=np.array(srows,dtype=float);assert [x['name'] for x in sf]==['wavelength','flux','flux_error']
    root=ET.parse(d/'Source-GaiaXPy-real-XpFilter_v375wiv142r.xml').getroot()
    grid=np.array([float(e.text) for e in root.find('XpMerge/sampleMeanWavelengths')])
    np.testing.assert_array_equal(grid,samples[:,0]);assert len(grid)==343
    env={'np':np,'ndarray':np.ndarray,'nan':np.nan}
    tree=ast.parse((d/'Source-GaiaXPy-sampled_spectrum-pinned-v1.py').read_text())
    cls=next(e for e in tree.body if isinstance(e,ast.ClassDef) and e.name=='SampledSpectrum')
    for name in ['_sample_flux','_sample_error','_sample_covariance']:
        fn=next(e for e in cls.body if isinstance(e,ast.FunctionDef) and e.name==name);fn.decorator_list=[]
        exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),name,'exec'),env)
    tree=ast.parse((d/'Source-GaiaXPy-calibration_absolute_sampled_spectrum-pinned-v1.py').read_text())
    cls=next(e for e in tree.body if isinstance(e,ast.ClassDef))
    fn=next(e for e in cls.body if isinstance(e,ast.FunctionDef) and e.name=='__merge_output')
    class Bands:bp='bp';rp='rp'
    env['BANDS']=Bands
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'merge','exec'),env)
    split={};merge={};propagated=np.zeros((343,343));checks=[]
    for band in ['bp','rp']:
        n=int(row[f'{band}_n_parameters'])
        errors=np.fromstring(row[f'{band}_coefficient_errors'],sep=' ')
        coeff=np.fromstring(row[f'{band}_coefficients'],sep=' ')
        packed=np.fromstring(row[f'{band}_coefficient_correlations'],sep=' ')
        assert n==55 and len(errors)==len(coeff)==n and len(packed)==n*(n-1)//2
        corr=np.eye(n)
        for j in range(1,n):
            for i in range(j):corr[i,j]=corr[j,i]=packed[j*(j-1)//2+i]
        stdev=float(row[f'{band}_standard_deviation'])
        cn=(errors[:,None]*errors[None,:])*corr/stdev**2
        cu=(errors[:,None]*errors[None,:])*corr
        item=root.find(f'XpSampling/{band}SampledBases');assert int(item.attrib['dimension'])==55
        design=np.array([float(e.text) for e in item]).reshape(343,55).T
        merge[band]=np.array([float(e.text) for e in root.find(f'XpMerge/{band}Weights')])
        flux=env['_sample_flux'](coeff,design)
        error=env['_sample_error'](cn,design,stdev)
        source_cov=env['_sample_covariance'](cn,design)
        weighted=design*merge[band][None,:]
        physical=weighted.T@cu@weighted
        np.testing.assert_allclose(error**2,np.sum(design*(cu@design),axis=0),rtol=1e-12,atol=0)
        split[band]={'flux':flux,'error':error,'cov':source_cov}
        propagated+=physical
        checks.append({'band':band,'basisID':row[f'{band}_basis_function_id'],'dimensions':[55,343],
                       'standardDeviation':stdev,'marginalNormalisationCancellationVerified':True})
    class Result:pass
    result=Result();env['__merge_output'](result,split,merge,True)
    np.testing.assert_allclose(np.diag(propagated),result.error**2,rtol=1e-12,atol=0)
    # Rounding asymmetry is retained and measured, not silently removed.
    relative=lambda a,b:float(np.max(np.abs(a-b)/np.maximum(np.abs(b),np.finfo(float).tiny)))
    flux_rel=relative(result.flux,samples[:,1]);err_rel=relative(result.error,samples[:,2])
    compatibility={'fluxMaximumRelativeDifference':flux_rel,'errorMaximumRelativeDifference':err_rel,
                   'fluxWithinPreregisteredTolerance':flux_rel<=protocol['sampledCompatibilityRtol'],
                   'errorWithinPreregisteredTolerance':err_rel<=protocol['sampledCompatibilityRtol']}
    band_integrals=[]
    nodes,nodeweights=np.polynomial.legendre.leggauss(3)
    for center in protocol['hypotheticalBandCentersNm']:
        for width in protocol['hypotheticalWidthsNm']:
            lo=center-width/2;hi=center+width/2;weights=np.zeros(len(grid))
            for j in range(len(grid)-1):
                a=max(lo,grid[j]);b=min(hi,grid[j+1])
                if b<=a:continue
                x=(a+b)/2+(b-a)/2*nodes;qw=(b-a)/2*nodeweights
                fraction=(x-grid[j])/(grid[j+1]-grid[j])
                # Photon proportional kernel lambda; hc omitted, explicitly relative units.
                weights[j]+=np.sum(qw*x*(1-fraction));weights[j+1]+=np.sum(qw*x*fraction)
            flux=float(weights@result.flux)
            fullvar=float(weights@propagated@weights)
            diagonalvar=float((weights**2)@np.diag(propagated))
            band_integrals.append({'centerNm':center,'widthNm':width,'kernel':'lambda times rectangular T, omitted common 1/hc',
                                  'integral':flux,'conditionalFormalVariance':fullvar,
                                  'diagonalOnlyVariance':diagonalvar,'varianceRatioFullToDiagonal':fullvar/diagonalvar,
                                  'relativeFormalSigma':np.sqrt(fullvar)/abs(flux),
                                  'physicalPassbandMeasured':False})
    result_report={'status':'PINNED_REAL_CANDIDATE_NUMERIC_DIAGNOSTIC_NOT_PHYSICAL_VALIDATION',
        'sourceId':row['source_id'],'continuousSolutionId':row['solution_id'],
        'modelSolutionId':root.findtext('solutionId'),'solutionIdsIdentical':row['solution_id']==root.findtext('solutionId'),
        'basisIdCompatibilityIndependentlyEstablished':False,'samplingGridExactlyMatches':True,
        'sampleCount':343,'bands':checks,'compatibility':compatibility,
        'sourceCovarianceAsymmetryRelativeToMaxEntry':float(np.max(np.abs(result.covariance-result.covariance.T))/np.max(np.abs(result.covariance))),
        'sourceCovarianceDiagonalRelativeDifferenceFromErrorSquared':relative(np.diag(result.covariance),result.error**2),
        'conditionalCovarianceAsymmetryRelativeToMaxEntry':float(np.max(np.abs(propagated-propagated.T))/np.max(np.abs(propagated))),
        'hypotheticalBandDiagnostics':band_integrals,
        'limits':protocol['limits'],'scientificAdmission':False,'nativeCallsAdded':0}
    return result_report,{'gridNm':grid,'predictedFlux':result.flux,'predictedError':result.error,
                          'ESAFlux':samples[:,1],'ESAError':samples[:,2],
                          'conditionalCovariance':propagated,'pinnedSourceCovariance':result.covariance}

if __name__=='__main__':
    directory=Path(sys.argv[1]);report,arrays=analyze(directory)
    if len(sys.argv)>2 and sys.argv[2]=='--replay':
        expected=json.loads((directory/'Studio-GaiaXPy-campionamento-reale-v1.json').read_text())
        assert report==expected
        with np.load(directory/'Matrici-GaiaXPy-campionamento-reale-v1.npz',allow_pickle=False) as saved:
            assert set(saved.files)==set(arrays)
            for name,value in arrays.items():np.testing.assert_allclose(saved[name],value,rtol=1e-12,atol=0)
        print(json.dumps({'status':'OFFLINE_REPLAY_PASS','samples':343,'matrixShapes':[343,343], 'bandsIntegrated':len(report['hypotheticalBandDiagnostics']),'scientificAdmission':False}))
    else:
        with (directory/'Studio-GaiaXPy-campionamento-reale-v1.json').open('x') as f:json.dump(report,f,indent=2)
        with (directory/'Matrici-GaiaXPy-campionamento-reale-v1.npz').open('xb') as f:np.savez_compressed(f,**arrays)
        print(json.dumps(report))
