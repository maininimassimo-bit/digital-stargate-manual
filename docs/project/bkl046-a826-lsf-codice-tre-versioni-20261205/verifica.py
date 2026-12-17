import hashlib,io,json,re,sys,tarfile
from pathlib import Path
root=Path(sys.argv[1])
kit=root/'BKL046-30Dor-A826-mappa-calibrazioni-20261204'
def sha(b):return hashlib.sha256(b).hexdigest()
pins={
 '1.6':'6c4715cd3e3a1a9986a319a256ccbbdb0d992931c8ada342c1de40635bed44d6',
 '1.6.2':'a4e3ad0074d4487e65631b539ae64efc950aab7a881b79f0ee8e97e6e7802a4a',
 '2.8.7':'c74a958eb3c02b3e209dcecff63700db557d2f3fd186a64d9b3df4aa5054c658'}
files=('muse/muse_lsf_params.c','recipes/muse_create_sky.c','recipes/muse_scipost.c')
def collect(t,version):
    return {f:t.extractfile(f'muse-{version}/{f}').read() for f in files}
copies={}
for v in ('1.6','1.6.2'):
    raw=(kit/f'muse-kit-{v}.tar.gz').read_bytes()
    assert sha(raw)==pins[v]
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        b=t.extractfile(f'muse-kit-{v}/muse-{v}.tar.gz').read()
    with tarfile.open(fileobj=io.BytesIO(b)) as t:copies[v]=collect(t,v)
v='2.8.7'
raw=(root/'BKL046-30Dor-A826-scipost-ingressi-20261205'/'cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz').read_bytes()
assert sha(raw)==pins[v]
with tarfile.open(fileobj=io.BytesIO(raw)) as t:copies[v]=collect(t,v)
assert copies['1.6']==copies['1.6.2']
def function(blob,name):
    start=list(re.finditer(rb'^'+name.encode()+rb'\(',blob,re.M))
    assert len(start)==1
    fragment=blob[start[0].start():]
    end=re.search(rb'^}',fragment,re.M)
    return fragment[:end.end()]
names=['muse_lsf_params_load','muse_lsf_G','muse_lsf_params_apply','muse_lsf_params_spectrum','muse_lsf_fwhm_lambda']
checks={}
for name in names:
    bodies=[function(copies[v]['muse/muse_lsf_params.c'],name) for v in pins]
    assert len(set(bodies))==1
    checks[name]=dict(bytes=len(bodies[0]),sha256=sha(bodies[0]))
assert all(copies['1.6'][path]!=copies['2.8.7'][path] for path in files)
r=dict(schema='BKL046_A826_LSF_SOURCE_VERSION_COMPARISON_V1',archiveSha256=pins,
       sourceFileSha256={v:{path:sha(b) for path,b in d.items()} for v,d in copies.items()},
       filesExactlySharedBy16And162=list(files),functionsExactlySharedAcrossThreeVersions=checks,
       fullRecipesIdenticalBetween16And287=False,historical161ExactSourceRetrieved=False,
       compiledBehaviorVerified=False,scientificClosuresAdded=0)
b=(json.dumps(r,indent=2)+'\n').encode()
p=Path(sys.argv[2])
with p.open('xb') as f:f.write(b)
assert p.read_bytes()==b
print(sha(b))