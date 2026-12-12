import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile

root=Path(sys.argv[1])
source=root/'BKL046-30Dor-A826-origine-e-archivio-20261204'
stages=root/'BKL046-30Dor-A826-scipost-ingressi-20261205'
kits=root/'BKL046-A826-LSF-kit-ESO-20261205'
sep='MU_GLSP_140901A_lsf_profile_slow_wfm-e.fits'
dec='MU_GLSP_141201A_lsf_profile_slow_wfm-e.fits'
def sha(data):
    return hashlib.sha256(data).hexdigest()

log=(source/'pipeline-A826.log').read_bytes()
assert sha(log)=='c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39'
trace={'sky':[],'post':[]}
rx=re.compile(r'^\[MUSE\.(.+?)_(sky|pst)\.rblog\] SOF_CONTENT\s+\$\{DFO_CAL_DIR\}/gen/(\S+)\s+LSF_PROFILE CALIB')
for index,line in enumerate(log.decode().splitlines(),1):
    m=rx.match(line)
    if m:
        exposure,tag,leaf=m.groups()
        trace['sky' if tag=='sky' else 'post'].append(dict(exposure=exposure,leaf=leaf,line=index))
assert len(trace['sky'])==1 and trace['sky'][0]['leaf']==dec
assert len(trace['post'])==4 and all(x['leaf']==sep for x in trace['post'])
assert len({x['exposure'] for x in trace['post']})==4
verified=[]
for i in range(1,5):
    package=stages/f'pacchetto-posa-{i:02d}'
    sof=(package/'stage.sof').read_bytes()
    checksums=(package/'SHA256SUMS').read_bytes()
    token=[x.split()[0].rsplit('/',1)[-1] for x in sof.decode().splitlines() if x.endswith(' LSF_PROFILE')]
    checksum=[x.split()[0] for x in checksums.decode().splitlines() if x.endswith('  '+sep)]
    assert token==[sep] and checksum==['f1f6235369bce2331173a7a18a0e044627b92fb1cbfeed80715da371aaaca592']
    with tarfile.open(package/'ingressi.tar',mode='r:') as t:
        members=[m for m in t if m.isfile() and m.name.rsplit('/',1)[-1]==sep]
        assert len(members)==1
        data=t.extractfile(members[0]).read()
        assert sha(data)==checksum[0]
    verified.append(dict(pose=i,leaf=sep,lsfSha256=sha(data),sofSha256=sha(sof)))
examined=[]
for v,pin in [('0.18.5-1','d87a6a233daf99476f523fe8fbdf3bc1cdf3b54918d2c624d567d1b8e17950ff'),
              ('0.18.5-3','a360f83fadf64fee689cbe08a974cfaa806be4b08b5af9292b40f65b1fded7d3')]:
    name=f'muse-kit-{v}.tar.gz'
    data=(kits/name).read_bytes()
    assert sha(data)==pin
    with tarfile.open(fileobj=io.BytesIO(data)) as t: embedded=t.extractfile(f'muse-kit-{v}/muse-calib-0.18.5.tar.gz').read()
    with tarfile.open(fileobj=io.BytesIO(embedded)) as t:
        found=[dict(leaf=Path(m.name).name,sha256=sha(t.extractfile(m).read())) for m in t if m.isfile() and 'lsf' in m.name.lower()]
    assert [x['leaf'] for x in found]==['lsf_table.fits']
    examined.append(dict(url='https://ftp.eso.org/pub/dfs/pipelines/muse/'+name,archiveSha256=pin,lsfMembers=found))
r=dict(schema='BKL046_A826_STAGE_SPECIFIC_LSF_HISTORICAL_SOF_V1',historicalLogSha256=sha(log),historicalSof=trace,
       retainedScipostInputs=verified,earlierOfficialKitsInspected=examined,
       historicalLsfBytesIndependentlyVerified=False,scientificClosuresAdded=0)
with Path(sys.argv[2]).open('x',encoding='utf-8',newline='\n') as f:f.write(json.dumps(r,indent=2)+'\n')
print(json.dumps(dict(sky=trace['sky'],post=trace['post'],stageRecords=len(verified))))