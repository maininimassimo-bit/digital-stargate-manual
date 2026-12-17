from astropy.io import fits
from decimal import Decimal
import hashlib,io,json,re,sys,tarfile,xml.etree.ElementTree as ET
from pathlib import Path
root=Path(sys.argv[1])
sci=root/'BKL046-30Dor-A826-proiezione-IFU24-20261204'
post=root/'BKL046-30Dor-A826-scipost-ingressi-20261205'
def sha(b):return hashlib.sha256(b).hexdigest()
raw=(sci/'acquisizione.json').read_bytes()
assert sha(raw)=='8e0b180a690bb6c23cffc615c025a68b041ef84d0b18bb4050a072de77e04290'
history={}
for row in json.loads(raw):
    b=(sci/row['name']).read_bytes()
    assert sha(b)==row['sha256']
    h=fits.getheader(io.BytesIO(b))
    assert h['ESO PRO REC2 ID']=='muse_scipost' and h['ESO PRO REC2 PIPE ID']=='muse/1.6.1'
    opts={str(x.value).removeprefix('muse.muse_scipost.'):h[x.keyword.removesuffix('NAME')+'VALUE']
          for x in h.cards if re.fullmatch(r'ESO PRO REC2 PARAM\d+ NAME',x.keyword)}
    assert len(opts)==25
    history[row['id']]=opts
historical=next(iter(history.values()))
assert len(history)==4 and all(opts==historical for opts in history.values())
src=(post/'cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz').read_bytes()
assert sha(src)=='c74a958eb3c02b3e209dcecff63700db557d2f3fd186a64d9b3df4aa5054c658'
with tarfile.open(fileobj=io.BytesIO(src)) as t:
    xml_raw=t.extractfile('muse-2.8.7/recipes/muse_scipost.xml').read()
    pix=t.extractfile('muse-2.8.7/muse/muse_resampling.c').read()
assert b'aParams->pfx = aParams->pfy = atof(cpl_array_get_string(pf, 0));' in pix
assert b'aParams->pfl = atof(cpl_array_get_string(pf, 1));' in pix
modern={x.attrib['name']:(x.attrib.get('type','string'),x.findtext('default')) for x in ET.fromstring(xml_raw).findall('.//parameter') if 'name' in x.attrib}
assert len(modern)==29
launcher=(post/'ricetta-scipost.sh').read_bytes()
assert sha(launcher)=='816b6db40b6275b3e94ed5d3f8dd2f438c38fefd8946a76d7262a3c2b62347af'
command=next(line for line in launcher.decode().splitlines() if '--skymethod=' in line)
args=dict(re.findall(r'--([\w-]+)=([^\s\\]+)',command))
assert set(args)=={'skymethod','save','format'} and all(historical[k]==v for k,v in args.items())
matched=[]
different=[]
for name,value in historical.items():
    if name not in modern:continue
    typ,default=modern[name]
    compare=args.get(name,default)
    if typ in ('int','double') and None not in (value,compare):
        equal=Decimal(str(value))==Decimal(str(compare))
    elif name=='pixfrac':
        assert value=='0.8' and compare=='0.8,0.8'
        equal=True
    else:equal=value==compare
    (matched if equal else different).append(name)
log=(root/'BKL046-30Dor-A826-origine-e-archivio-20261204'/'pipeline-A826.log').read_bytes()
assert sha(log)=='c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39'
lines=[l for l in log.decode().splitlines() if 'muse_scipost:' in l and 'Starting resampling' in l]
assert len(lines)==4 and all('f=0.800,0.800,0.800, loop distance ld=1' in x for x in lines)
r=dict(schema='BKL046_A826_SCIPOST_HISTORICAL_PARAMETERS_V1',historicalCubeHeaders=list(history),
       historicalParameters=historical,declaredModernDefaults={k:v[1] for k,v in modern.items()},
       scipostScriptSha256=sha(launcher),modernRecipeXmlSha256=sha(xml_raw),resamplingSourceSha256=sha(pix),
       explicitOverrides=args,sharedParametersMatching=matched,sharedParametersDiffering=different,
       historicalOnly=sorted(set(historical)-set(modern)),modernOnly=sorted(set(modern)-set(historical)),
       pixfracXYZHistoricalLogged=[0.8,0.8,0.8],pixfracXYZModernFromSource=[0.8,0.8,0.8],
       modernEffectiveLogVerified=False,scientificClosuresAdded=0)
b=(json.dumps(r,indent=2)+'\n').encode()
p=Path(sys.argv[2])
with p.open('xb') as f:f.write(b)
assert p.read_bytes()==b
print(sha(b),len(matched),different,r['historicalOnly'],r['modernOnly'])