import json,runpy,sys
from pathlib import Path
positive=Path(r'O:\BKL046-NGC104-controlli-positivi-v1')
local=Path(sys.argv[1])
m=runpy.run_path(str(positive/'verifica-astrometria.py'))
cfg=json.loads((positive/'protocollo-astrometria-ngc104.json').read_bytes())
prior=json.loads((positive/'riscontro-astrometria-ngc104.json').read_bytes())
new=json.loads((local/'riscontro-flc-17979.json').read_bytes())
ids,arr=m['catalogue'](m['prior']/'gaia-dr3.csv',cfg)
selected=sorted({row['root'] for row in new['pairs'] if row['reference']=='jdg302ctq' and row['rank']>=.75})
if selected!=['jfln06uxq','jfln06v3q']:
    raise ValueError(selected)
anchor={p['gaiaDR3']:p for p in prior['pairedHoldout'][0]['matches']}
results={}
for root in selected:
    row,points=m['exposure'](local/'flc'/f'{root}_flc.fits',new['files'][root],ids,arr,cfg)
    shared=[(str(i),points[i]) for i in sorted(points) if str(i) in anchor]
    results[root]=dict(row,matchedExistingStars=len(shared),points=dict(shared))
out=dict(sourceSha256=m['sha'](local/'riscontro-flc-17979.json'),
         protocolSha256=m['sha'](positive/'protocollo-astrometria-ngc104.json'),
         referenceSha256=m['sha'](positive/'riscontro-astrometria-ngc104.json'),
         sameCatalogue=True,results=results,photometryMeasured=False,scientificClosures=0)
body=(json.dumps(out,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
path=local/'riscontro-astrometria-17979.json'
if sys.argv[2:]==['--verify']:
    if path.read_bytes()!=body:raise ValueError('Replay differs')
else:
    with path.open('xb') as f:f.write(body)
print(json.dumps({r:dict(chips={k:(c['status'],c.get('holdoutP90Px')) for k,c in x['chips'].items()},
                        matched=x['matchedExistingStars']) for r,x in results.items()}))
