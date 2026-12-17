import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

first='75d26d8e49bae8d86bb1767cab2fb21bc827583e671d11411916ded23394e5dc'
second='b807367331c7029eccf89a13ad13a0c42b7e82bc17fad00e716d7635482d4c7c'
profiles=('native','broad','middle','narrow')

def verify(path,expected):
    data=Path(path).read_bytes()
    assert hashlib.sha256(data).hexdigest()==expected
    return json.loads(data)

native=verify(sys.argv[1],first)
smooth=verify(sys.argv[2],second)
assert not native['calibrationHoldoutEstablished'] and not smooth['effectiveGaiaKernelMeasured']
matching={obj['sourceId']:obj for obj in smooth['targets']}
assert len(matching)==len(native['targets'])==9
rows=[]
for obj in native['targets']:
    ref=matching[obj['sourceId']]
    assert obj['target']==ref['target']
    replacements={(r['numeratorCenterNm'],r['widthNm'],r['profile']):r['residual'] for r in ref['colors']}
    assert len(replacements)==16 and len(obj['colors'])==4
    for data in obj['colors']:
        n,w=data['numeratorCenterNm'],data['widthNm']
        sigma=data['gaiaFormalLogColorSigma']
        assert math.isfinite(sigma) and sigma>0 and data['denominatorCenterNm']==656.3
        assert abs(data['colorResidual']-replacements[n,w,'native'])<=5e-16
        residuals={k: math.log1p(replacements[n,w,k]) for k in profiles}
        multiples={k:abs(t)/sigma for k,t in residuals.items()}
        chosen=[residuals[k] for k in profiles if k!='native']
        rows.append(dict(sourceId=obj['sourceId'],target=obj['target'],numeratorNm=n,widthNm=w,
                         gaiaFormalLogSigma=sigma,logResidual=residuals,absoluteResidualToFormalSigma=multiples,
                         convolutionSpreadToFormalSigma=(max(chosen)-min(chosen))/sigma,
                         minConvolvedAbsoluteResidualToFormalSigma=min(multiples[k] for k in profiles if k!='native')))
assert len(rows)==36 and len({(x['sourceId'],x['numeratorNm'],x['widthNm']) for x in rows})==36
summary=[]
for n,w in sorted({(x['numeratorNm'],x['widthNm']) for x in rows}):
    subset=[x for x in rows if (x['numeratorNm'],x['widthNm'])==(n,w)]
    assert len(subset)==9
    def desc(vals):
        vals=list(vals)
        return dict(median=statistics.median(vals),maximum=max(vals),overOne=sum(v>1 for v in vals))
    summary.append(dict(numeratorNm=n,widthNm=w,
                        residualsByProfile={k:desc(x['absoluteResidualToFormalSigma'][k] for x in subset) for k in profiles},
                        spread=desc(x['convolutionSpreadToFormalSigma'] for x in subset),
                        bestConvolvedDescriptive=desc(x['minConvolvedAbsoluteResidualToFormalSigma'] for x in subset)))
r=dict(schema='BKL046_GAIA_NGSL_FORMAL_SCALE_COMPARISON_V1',inputSha256=[first,second],
       sources=9,ratioComparisons=36,profilesPerComparison=4,summary=summary,rows=rows,
       statisticalSignificanceAssigned=False,ngslUncertaintyPropagated=False,calibrationHoldoutEstablished=False,
       measuredEffectiveGaiaKernel=False,scientificClosuresAdded=0)
with Path(sys.argv[3]).open('x',encoding='utf-8',newline='\n') as f: f.write(json.dumps(r,indent=2,allow_nan=False)+'\n')
print(json.dumps(summary))