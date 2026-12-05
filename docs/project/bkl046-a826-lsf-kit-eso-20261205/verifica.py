import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile

from astropy.io import fits

published='https://ftp.eso.org/pub/dfs/pipelines/muse/'
versions={'1.0':'bc7a573473ecff226a56dc24fd6e94c831edb90ba47ef12fa5e34e0d8fb7b620',
          '1.0.1':'879ebca57dca5c5745fc370c9fb0b43fcb3d1fc3ae76192515c09797add72adc'}
leaf='MU_GLSP_141201A_lsf_profile_slow_wfm-e.fits'

def sha(b):
    return hashlib.sha256(b).hexdigest()

def select(t, leaf):
    return t.extractfile(t.getmember(leaf)).read()

p,s=map(Path,sys.argv[1:3])
manifest=(s/'completo.json').read_bytes()
assert sha(manifest)=='22d05101b513806f4e6cb0654519ff482bc85b5498a279b221dfd4ab030b1e87'
def entries(val):
    if isinstance(val,dict):
        yield val
        for item in val.values():yield from entries(item)
    elif isinstance(val,list):
        for item in val:yield from entries(item)
matches=[x for x in entries(json.loads(manifest)) if x.get('name')==leaf and x.get('role')=='LSF_PROFILE']
assert len(matches)==1
pinned=matches[0]
result=[]
payload=None
for v,expected in versions.items():
    archive=f'muse-kit-{v}.tar.gz'
    calib=f'muse-kit-{v}/muse-calib-{v}.tar.gz'
    member=f'muse-calib-{v}/cal/lsf_profile_slow_wfm-e.fits'
    raw=(p/archive).read_bytes()
    assert sha(raw)==expected
    with tarfile.open(fileobj=io.BytesIO(raw)) as t: embedded=select(t,calib)
    with tarfile.open(fileobj=io.BytesIO(embedded)) as t: data=select(t,member)
    assert len(data)==pinned['bytes'] and sha(data)==pinned['sha256']
    assert payload is None or payload==data
    payload=data
    result.append(dict(url=published+archive,archiveSha256=expected,calibrationArchive=calib,member=member))
with tarfile.open(s/'pacchetto-completo'/'ingressi.tar',mode='r:') as t:
    found=[m for m in t if m.isfile() and m.name.rsplit('/',1)[-1]==leaf]
    assert len(found)==1 and t.extractfile(found[0]).read()==payload
with fits.open(io.BytesIO(payload),checksum=False,memmap=False) as t:
    assert len(t)==25 and all(h.verify_checksum()==1 and h.verify_datasum()==1 for h in t)
    h=t[0].header
    header={key:h[key] for key in ('ARCFILE','DATE','DATE-OBS','ESO PRO CATG','ESO PRO REC1 PIPE ID')}
report=dict(schema='BKL046_A826_LSF_OFFICIAL_KIT_BYTE_RECONCILIATION_V1',kits=result,
            stagedLeaf=leaf,fitsSha256=sha(payload),fitsBytes=len(payload),fitsHdus=25,
            header=header,fitsChecksumsVerified=True,retainedStageMatchesOfficialBytes=True,
            fullSkyManifestSha256=sha(manifest),historicalRunInputBytesIndependentlyVerified=False,
            scientificEquivalenceVerified=False,scientificClosuresAdded=0)
with Path(sys.argv[3]).open('x',encoding='utf-8',newline='\n') as f:f.write(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))