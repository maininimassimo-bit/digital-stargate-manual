from pathlib import Path
from xml.etree import ElementTree as ET
import hashlib,json,math,sys,zipfile
import numpy as np

D=Path(sys.argv[1]);report=json.loads((D/'Studio-GaiaXPy-campionamento-reale-v1.json').read_text())
with zipfile.ZipFile(D/'Source-ESA-XP_CONTINUOUS-4458990005388621952-v1.zip') as z:
    assert len(z.namelist())==1
    vt=ET.fromstring(z.read(z.namelist()[0]))
tag=lambda e:e.tag.rsplit('}',1)[-1]
table=next(e for e in vt.iter() if tag(e)=='TABLE')
fields=[e.attrib['name'] for e in table if tag(e)=='FIELD']
row=next(e for e in table.iter() if tag(e)=='TR')
data=dict(zip(fields,[e.text for e in row]))
xml=ET.parse(D/'Source-GaiaXPy-real-XpFilter_v375wiv142r.xml').getroot()
grid=[float(e.text) for e in xml.find('XpMerge/sampleMeanWavelengths')]
with np.load(D/'Matrici-GaiaXPy-campionamento-reale-v1.npz',allow_pickle=False) as arrays:
    flux=[0.]*343;variance=[0.]*343;band_data={}
    for band in ['bp','rp']:
        c=[float(x) for x in data[band+'_coefficients'].split()]
        errors=[float(x) for x in data[band+'_coefficient_errors'].split()]
        packed=[float(x) for x in data[band+'_coefficient_correlations'].split()]
        # Independent row-major lower triangle reconstruction.
        covariance=[[0.]*55 for _ in range(55)];index=0
        for i in range(55):
            covariance[i][i]=errors[i]**2
            for j in range(i):
                covariance[i][j]=covariance[j][i]=packed[index]*errors[i]*errors[j];index+=1
        flat=[float(e.text) for e in xml.find('XpSampling/'+band+'SampledBases')]
        design=[flat[i*55:(i+1)*55] for i in range(343)]
        weights=[float(e.text) for e in xml.find('XpMerge/'+band+'Weights')]
        for k in range(343):
            flux[k]+=weights[k]*math.fsum(c[i]*design[k][i] for i in range(55))
            variance[k]+=weights[k]**2*math.fsum(design[k][i]*covariance[i][j]*design[k][j] for i in range(55) for j in range(55))
        band_data[band]=(design,weights,covariance)
    np.testing.assert_allclose(flux,arrays['predictedFlux'],rtol=1e-12,atol=0)
    np.testing.assert_allclose(variance,arrays['predictedError']**2,rtol=1e-12,atol=0)
    for item in report['hypotheticalBandDiagnostics']:
        lo=item['centerNm']-item['widthNm']/2;hi=item['centerNm']+item['widthNm']/2
        weights=[0.]*343
        # Closed polynomial moments in local coordinate, independent of quadrature.
        for k in range(342):
            a=max(lo,grid[k]);b=min(hi,grid[k+1])
            if b<=a:continue
            x=grid[k];h=grid[k+1]-x;u=a-x;v=b-x
            m1=(v*v-u*u)/2;m2=(v**3-u**3)/3
            weights[k]+=x*(v-u)+(1-x/h)*m1-m2/h
            weights[k+1]+=x/h*m1+m2/h
        val=math.fsum(weights[k]*flux[k] for k in range(343));var=0.
        for design,merge,covariance in band_data.values():
            q=[math.fsum(weights[k]*merge[k]*design[k][i] for k in range(343)) for i in range(55)]
            var+=math.fsum(q[i]*covariance[i][j]*q[j] for i in range(55) for j in range(55))
        np.testing.assert_allclose(val,item['integral'],rtol=1e-12,atol=0)
        np.testing.assert_allclose(var,item['conditionalFormalVariance'],rtol=1e-12,atol=0)
result={'status':'PASS_INDEPENDENT_ALGEBRA_NOT_SCIENTIFIC_VALIDATION','sourceId':data['source_id'],'samplesVerified':343,
        'marginalVariancesVerified':343,'bandIntegralsAndCoefficientSpaceVariancesVerified':6,
        'methods':['Independent lower-triangle parser, scalar math.fsum coefficient propagation.','Closed local-coordinate polynomial integration, coefficient-space quadratic variances.'],
        'covarianceScalingAndMergeRestrictionsPreserved':True,'scientificAdmission':False,
        'verifierSha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
if len(sys.argv)>2 and sys.argv[2]=='--replay':
    expected=json.loads((D/'Verifica-indipendente-GaiaXPy-campionamento-reale-v1.json').read_text());assert result==expected
else:
    with (D/'Verifica-indipendente-GaiaXPy-campionamento-reale-v1.json').open('x') as f:json.dump(result,f,indent=2)
print(json.dumps(result))
