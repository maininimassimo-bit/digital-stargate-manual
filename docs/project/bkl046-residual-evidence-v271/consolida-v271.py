"""Tie the DECam branch evidence into the v270 public residual ledger."""
from base64 import b64decode
from hashlib import file_digest,sha1,sha256
import json
from pathlib import Path
from subprocess import check_output
import sys
from zipfile import ZipFile

ROOT=Path(__file__).parent
H=Path(r'U:\coordinatore-r4-bkl046')
ANCHOR='930f84e73a0981aed006e1c8db19db1b27147efa'
REPO='maininimassimo-bit/digital-stargate-manual'
ARCHIVE_SHA='9b672c5f4503bdeec2c95e726512cc6b1746e6c6d50b650774e36b15fd335802'
SATURATION_SHA='5c4bc1ab9f3c56a0657d2e3f89c3f4bb6126d414dd8eebcfc8cd0f9cdf385e27'
CHANGE_AXES={'PSF_PIXEL/3','DIFFUSE_BACKGROUND/3'}
COVERAGE=dict(requirements=4920,criteria=14521,ownerCriteriaOpen=19,
              scientificAxesOpen=25,scientificFamiliesOpen=7,scientificClosures=0)
BLOBS={
    270: {'rendiconto':'666e886503d37e138366a58a0754405432ef2aa4',
          'conoscenza':'d68e7ff7b1cafca24266fcb25c06b8456a7c2a31'},
    105: {'rendiconto':'0684d0d92f627e68a5405f440dd0fdb381454be7',
          'conoscenza':None}
}

def sha(data):
    return sha256(data).hexdigest()

def file_sha(path):
    with path.open('rb') as stream:
        return file_digest(stream,'sha256').hexdigest()

def encoded(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()

def create(path,raw):
    with path.open('xb') as f:
        f.write(raw)

def anchor(base,kind,version,online):
    name=f'{kind}-v{version}.json'
    path=f'docs/project/bkl046-residual-evidence-v{version}/{name}'
    dst=base/f'github-{name}'
    if online:
        full=json.loads(check_output(['gh','api',f'repos/{REPO}/contents/{path}?ref={ANCHOR}']))
        assert full['path']==path and full['encoding']=='base64'
        data=b64decode(full['content'])
        assert full['sha']==sha1(f'blob {len(data)}\0'.encode()+data,usedforsecurity=False).hexdigest()
        create(dst,data)
    data=dst.read_bytes()
    blob=sha1(f'blob {len(data)}\0'.encode()+data,usedforsecurity=False).hexdigest()
    assert BLOBS[version][kind] is None or blob==BLOBS[version][kind]
    return data,dict(path=path,commit=ANCHOR,blob=blob,sha256=sha(data))

def eligible(ledger):
    assert ledger['coverage']==COVERAGE and not ledger['finalKnowledgeAccepted']
    assert not ledger['completeGithubTransferVerified']
    assert len(ledger['axes'])==25 and len({a['id'] for a in ledger['axes']})==25
    assert all(a['open'] is True for a in ledger['axes'])
    assert len(ledger['ownerCriteria'])==19
    assert all(c['status']=='NOT_YET_SATISFIED' for c in ledger['ownerCriteria'])

def main(out,online):
    raw,pins={},{}
    for version in (270,105):
        for kind in ('rendiconto','conoscenza'):
            key=f'{kind}V{version}'
            raw[key],pins[key]=anchor(out,kind,version,online)
    base,delta=(json.loads(raw[f'rendicontoV{v}']) for v in (270,105))
    old_knowledge,addendum=(json.loads(raw[f'conoscenzaV{v}']) for v in (270,105))
    for ledger,version in ((base,270),(delta,105)):
        eligible(ledger)
        assert ledger['knowledgeSha256']==pins[f'conoscenzaV{version}']['sha256']
    assert old_knowledge['baseVersion']==addendum['baseVersion']=='1.171'
    assert {row['id'] for row in base['axes']}=={row['id'] for row in delta['axes']}
    owner_by_id={row['id']:row for row in base['ownerCriteria']}
    assert set(owner_by_id)=={row['id'] for row in delta['ownerCriteria']}
    for row in delta['ownerCriteria']:
        assert all(owner_by_id[row['id']][key]==value for key,value in row.items())

    package=H/'BKL046-rendiconto-v105.zip'
    assert file_sha(package)==ARCHIVE_SHA
    with ZipFile(package) as archive:
        assert archive.read('conoscenza-v105.json')==raw['conoscenzaV105']
        assert archive.read('rendiconto-v105.json')==raw['rendicontoV105']
    prior=H/'BKL046-riconciliazione-v270-saturazione-v1'/'BKL046-riconciliazione-v270-saturazione-v1.zip'
    assert file_sha(prior)==SATURATION_SHA
    with ZipFile(prior) as archive:
        saturation=json.loads(archive.read('rendiconto.json'))
        saturation_knowledge=sha(archive.read('conoscenza-addendum.json'))
        assert saturation['knowledgeSha256']==saturation_knowledge
        assert saturation['previousLedgerSha256']==pins['rendicontoV270']['sha256']
        eligible(saturation)

    by_axis={row['id']:row for row in delta['axes'] if 'additionalEvidenceV105' in row}
    assert set(by_axis)==CHANGE_AXES
    updated=[]
    for row in base['axes']:
        add=by_axis.get(row['id'])
        if add:
            extra={key:add[key] for key in ('additionalEvidenceV105','currentNextActionV105')}
            assert not ({'decamEvidenceV271','currentNextActionV271'} & row.keys())
            row=dict(row,decamEvidenceV271=extra['additionalEvidenceV105'],
                     currentNextActionV271=extra['currentNextActionV105'])
        updated.append(row)
    for a,b in zip(base['axes'],updated,strict=True):
        assert a=={k:v for k,v in b.items() if k not in ('decamEvidenceV271','currentNextActionV271')}

    additions=dict(decamV105=dict(archiveSha256=ARCHIVE_SHA,axes=sorted(CHANGE_AXES),
                                     sourcePins=addendum['sourcePins'],findings=addendum['findings']),
        localReferenceChain=dict(archive=prior.name,archiveSha256=SATURATION_SHA,
                                  knowledgeSha256=saturation_knowledge,publishedContents=False))
    delivery=dict(publicDocumentationUpdated=True,completeGithubTransferVerified=False,finalKnowledgeAccepted=False,
        historicalV1146=dict(bytes=35754463,sha256='16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd'),
        interimV1171=dict(bytes=103445718,sha256='25be4e999a09fecf4f883c7896714161e6c87ad177d30642abe160f58f9332f3'),
        requiredForFullRemoteReadback=['Confirm the exact recipients, permitted use, repository and external data scope',
            'Publish the authorized bytes via a suitable private or public carrier',
            'Download the published object independently and verify the full capsule and reconstructed knowledge digest'])
    add=dict(schema='BKL046_KNOWLEDGE_ADDENDUM_V271',baseVersion='1.171',parentSha256=pins['conoscenzaV270']['sha256'],
        sourcePins=pins,additions=additions,nativeTransition=addendum['nativeTransition'],delivery=delivery,
        scientificClosures=0,finalKnowledgeAccepted=False)
    add_raw=encoded(add)
    state=dict(base,schema='BKL046_RESIDUAL_EVIDENCE_V271_ADDENDUM',
        previousLedgerSha256=pins['rendicontoV270']['sha256'],knowledgeSha256=sha(add_raw),axes=updated,
        reconciliationV271=dict(sourcePins=pins,decamArchiveSha256=ARCHIVE_SHA,localReferenceArchiveSha256=SATURATION_SHA))
    assert state['ownerCriteria']==base['ownerCriteria'] and state['coverage']==COVERAGE
    create(out/'rendiconto-v271.json',encoded(state))
    create(out/'conoscenza-v271.json',add_raw)
    print(json.dumps(dict(parent=270,integrated=105,axesMerged=sorted(by_axis),coverage=COVERAGE)))

if __name__=='__main__':
    out=Path(sys.argv[1])
    assert sys.argv[2] in ('online','offline')
    main(out,sys.argv[2]=='online')

