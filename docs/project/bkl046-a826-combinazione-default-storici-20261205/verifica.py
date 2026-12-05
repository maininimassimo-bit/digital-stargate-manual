from astropy.io import fits
import ast,hashlib,io,json,re,sys,tarfile,xml.etree.ElementTree as ET
from decimal import Decimal
from pathlib import Path
root=Path(sys.argv[1])
work=root/'BKL046-30Dor-A826-finestra-combinazione-20261205'
def sha(b):return hashlib.sha256(b).hexdigest()
prior=(root/'BKL046-30Dor-A826-tabelle-effettive-ESO-20261204'/'riscontro.json').read_bytes()
assert sha(prior)=='a6d09d614a3afe3e679156fdb2ef18a52b277adc1af89f157998ab4db2ce45cd'
parent=root/'BKL046-30Dor-MUSE-cubo-ESO-20261203'/'ADP.2016-07-14T14-17-17.826.fits'
h=fits.getheader(parent)
header_sha=sha(h.tostring().encode('ascii'))
assert header_sha==json.loads(prior)['parentPrimaryHeaderSha256']
assert h['ESO PRO REC3 ID']=='muse_exp_combine' and h['ESO PRO REC3 PIPE ID']=='muse/1.6.1'
historic={str(c.value).removeprefix('muse.muse_exp_combine.'):h[c.keyword.removesuffix('NAME')+'VALUE']
          for c in h.cards if re.fullmatch(r'ESO PRO REC3 PARAM\d+ NAME',c.keyword)}
assert len(historic)==15
src=(root/'BKL046-30Dor-A826-scipost-ingressi-20261205'/'cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz').read_bytes()
assert sha(src)=='c74a958eb3c02b3e209dcecff63700db557d2f3fd186a64d9b3df4aa5054c658'
with tarfile.open(fileobj=io.BytesIO(src)) as t:
    xml=t.extractfile('muse-2.8.7/recipes/muse_exp_combine.xml').read()
modern={x.attrib['name']:(x.attrib.get('type','string'),x.findtext('default'))
        for x in ET.fromstring(xml).findall('.//parameter') if 'name' in x.attrib}
assert len(modern)==16
reads={}
for file in ['prepara-ingressi-combinazione.py','esegui-combinazioni-guest.py']:
    raw=(work/file).read_bytes()
    options=[ast.literal_eval(node.value) for node in ast.parse(raw).body if isinstance(node,ast.Assign)
             and any(isinstance(k,ast.Name) and k.id=='OPTIONS' for k in node.targets)]
    assert len(options)==1
    reads[file]=(sha(raw),dict(opt.removeprefix('--').split('=',1) for opt in options[0]))
assert len({tuple(sorted(x[1].items())) for x in reads.values()})==1
cli=next(iter(reads.values()))[1]
assert len(cli)==8 and cli.keys()<=historic.keys()
matched=[]
differing=[]
for k,v in historic.items():
    typ,default=modern[k]
    v2=cli.get(k,default)
    same=Decimal(v)==Decimal(v2) if typ in ('int','double') else v==v2
    (matched if same else differing).append(k)
weights=(work/'riscontro-pesatura.json').read_bytes()
ref=json.loads(weights)
assert not ref['historicalSofContainsOffsetList'] and not ref['historicalSofContainsOutputWcs']
grid=(work/'griglia-eso-verificata'/'ricevuta-griglia.json').read_bytes()
r=dict(schema='BKL046_A826_EXP_COMBINE_HISTORICAL_PARAMETERS_V1',historicalPrimaryHeaderSha256=header_sha,
       recipeXmlSha256=sha(xml),candidateSourceHashes={k:v[0] for k,v in reads.items()},
       historicalParameters=historic,declaredModernDefaults={k:v[1] for k,v in modern.items()},
       explicitCandidateOptions=cli,sharedParametersMatching=matched,sharedParametersDiffering=differing,
       modernOnly=sorted(set(modern)-set(historic)),historicalWeightsEvidenceSha256=sha(weights),
       candidateFixedOutputWcsEvidenceSha256=sha(grid),candidateAddsFixedOutputWcsForWindow=True,
       historicalSofContainsOffsetList=False,modernEffectiveLogVerified=False,scientificClosuresAdded=0)
b=(json.dumps(r,indent=2)+'\n').encode()
p=Path(sys.argv[2])
with p.open('xb') as f:f.write(b)
assert p.read_bytes()==b
print(sha(b),len(matched),differing,r['modernOnly'])