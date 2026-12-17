"""Reconcile the DECam radial sensitivity evidence into the v271 ledger."""
import argparse
from base64 import b64decode, b64encode
from hashlib import file_digest,sha1,sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).parent
H=Path(r'U:\coordinatore-r4-bkl046')
REPO='maininimassimo-bit/digital-stargate-manual'
BRANCH='docs/bkl046-spatial-stats-native-control-20261113'
HEAD='c5ab57ffdc93e31db708d8bc16bce2892b8bf932'
BASE='6e1677432fbf7b08178aa806efea0741b4898c4b'
OUT='docs/project/bkl046-residual-evidence-v272'
RADIAL='docs/project/bkl046-decam-psf-fondo-radiale-v1/README.md'
PARENT_ARC='dea8d09e5226263d35a8062da4e0dacdfb0908601a51f68bfdf3e27cdc435a60'
RADIAL_ARC='03bcc032d6e0bdb4988eaf9b9d59e9e6e16b9ed06f7a5671336038f49c8a8bb2'
RADIAL_REPORT='1e475c3ee027aafcfe8135788709e753dc0cde174b8a2f831ab6fdcd263be0fe'
RADIAL_CODE='8627f5c17c4bf83f63f859c50fe395756d66947dc26f059cc531ab94b8669dc5'
BLOBS={'rendiconto':'cf423beae2bbdc8975838492e50ec8cbed044d1d',
       'conoscenza':'5dc8620504690ac2488586092ecaf2c43d5d73d4'}
OUTPUT_NAMES=('README.md','consolida-v272.py','rendiconto-v272.json','conoscenza-v272.json','custodia.json')
AXES={'PSF_PIXEL/3',
      'DIFFUSE_BACKGROUND/3'}

def sha(raw):
    return sha256(raw).hexdigest()

def gh(*arguments, body=None):
    cmd=['gh','api',*arguments]
    return json.loads(subprocess.check_output(cmd,input=body))

def encoded(data):
    return (json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()

def save(path, raw):
    if path.exists():
        assert path.read_bytes()==raw, path
    else:
        with path.open('xb') as f:
            f.write(raw)

def content(path, commit, blob=None, offline=False):
    cache=ROOT/'fonti'/path.rsplit('/',1)[1]
    if offline:
        raw=cache.read_bytes()
    else:
        response=gh(f'repos/{REPO}/contents/{path}?ref={commit}')
        assert response['encoding']=='base64' and response['path']==path
        raw=b64decode(response['content'])
        git_blob=sha1(f'blob {len(raw)}\0'.encode()+raw,usedforsecurity=False).hexdigest()
        assert response['sha']==git_blob
        save(cache,raw)
    git_blob=sha1(f'blob {len(raw)}\0'.encode()+raw,usedforsecurity=False).hexdigest()
    assert blob is None or git_blob==blob
    return raw,dict(path=path,commit=commit,blob=git_blob,sha256=sha(raw))

def read_zip(path, digest, names):
    with path.open('rb') as f:
        assert file_digest(f,'sha256').hexdigest()==digest
    with ZipFile(path) as z:
        assert all(z.namelist().count(n)==1 for n in names)
        return {name:z.read(name) for name in names}

def reconcile(offline):
    (ROOT/'fonti').mkdir(exist_ok=True)
    raw={}
    pins={}
    for kind in BLOBS:
        raw[kind],pins[kind]=content(f'docs/project/bkl046-residual-evidence-v271/{kind}-v271.json',
                                    BASE,BLOBS[kind],offline)
    raw['radial'],pins['radial']=content(RADIAL,HEAD,offline=offline)
    assert all(v.encode() in raw['radial'] for v in (RADIAL_ARC,RADIAL_REPORT,RADIAL_CODE))
    archive=read_zip(H/'BKL046-rendiconto-v271.zip',PARENT_ARC,
                     tuple(f'{n}-v271.json' for n in BLOBS))
    assert all(raw[kind]==archive[f'{kind}-v271.json'] for kind in BLOBS)
    experiment=read_zip(H/'BKL046-DECam-PSF-fondo-radiale-v1.zip',RADIAL_ARC,
                        ('riscontro.json','replica.json','misura.py'))
    assert sha(experiment['misura.py'])==RADIAL_CODE
    assert sha(experiment['riscontro.json'])==RADIAL_REPORT
    assert experiment['riscontro.json']==experiment['replica.json']
    ledger,old,report=map(json.loads,(raw['rendiconto'],raw['conoscenza'],experiment['riscontro.json']))
    assert ledger['knowledgeSha256']==pins['conoscenza']['sha256']
    assert old['baseVersion']=='1.171' and not old['finalKnowledgeAccepted']
    assert ledger['coverage']==dict(requirements=4920,criteria=14521,ownerCriteriaOpen=19,
                     scientificAxesOpen=25,scientificFamiliesOpen=7,scientificClosures=0)
    assert report['syntheticFixtureVerified'] and not report['pixInsightStarted'] and report['scientificClosures']==0
    assert len({x['id'] for x in ledger['axes']})==25 and all(x['open'] for x in ledger['axes'])
    assert len({x['id'] for x in ledger['ownerCriteria']})==19
    assert all(x['status']=='NOT_YET_SATISFIED' for x in ledger['ownerCriteria'])
    summaries={k:v['summary'] for k,v in report['results'].items()}
    assert set(summaries)=={'Orion','M20'}
    assert all(s['nominalContrasts']==3 and s['stableSign']==1 for s in summaries.values())
    study=dict(axes=sorted(AXES),archiveSha256=RADIAL_ARC,reportSha256=RADIAL_REPORT,
        codeSha256=RADIAL_CODE,publicRecord=pins['radial'],results=summaries,
        heldOutSamePixelsForModels=True,apertureBackgroundExtrapolation=True,
        reusedM20Pair=True,independentFieldConfirmation=False,
        findings=['No systematic prediction advantage across the two fields.',
            'One Orion contrast retains its sign across the two procedures; another loses its sign stability.',
            'One M20 visit gives a sign-stable contrast under the radial sensitivity procedure.'],
        limitations=['The interval partition also changes between the prior affine report and this radial test.',
            'Annular prediction does not validate the extrapolated background inside the aperture.',
            'The same pair and detector are reused across M20 visits.'])
    next_steps={
        'PSF_PIXEL/3':'Freeze a model-selection rule and test the chromatic wing contrast on disjoint pairs, CCDs and fields.',
        'DIFFUSE_BACKGROUND/3':'Use independent diffuse controls with aperture support to validate extrapolation and quantify uncertainty.'
    }
    successor=[]
    observed=set()
    for row in ledger['axes']:
        if row['id'] in AXES:
            assert 'decamRadialEvidenceV272' not in row and 'currentNextActionV272' not in row
            observed.add(row['id'])
            row=dict(row,decamRadialEvidenceV272=RADIAL_REPORT,currentNextActionV272=next_steps[row['id']])
        successor.append(row)
    assert observed==AXES
    assert all(a=={k:v for k,v in b.items() if k not in ('decamRadialEvidenceV272','currentNextActionV272')}
               for a,b in zip(ledger['axes'],successor,strict=True))
    add=dict(schema='BKL046_KNOWLEDGE_ADDENDUM_V272',baseVersion=old['baseVersion'],
        parentSha256=pins['conoscenza']['sha256'],sourcePins=pins,additions=dict(decamRadialSky=study),
        nativeTransition=old['nativeTransition'],delivery=old['delivery'],
        scientificClosures=0,finalKnowledgeAccepted=False)
    add_bytes=encoded(add)
    latest=dict(ledger,schema='BKL046_RESIDUAL_EVIDENCE_V272_ADDENDUM',axes=successor,
        previousLedgerSha256=pins['rendiconto']['sha256'],knowledgeSha256=sha(add_bytes),
        reconciliationV272=dict(sourcePins=pins,parentArchiveSha256=PARENT_ARC,radialStudy=study))
    assert not latest['completeGithubTransferVerified'] and not latest['finalKnowledgeAccepted']
    assert latest['ownerCriteria']==ledger['ownerCriteria']
    receipt=encoded(dict(schema='BKL046_V272_CUSTODY_V1',parentPublication=pins,
        parentArchiveSha256=PARENT_ARC,radialArchiveSha256=RADIAL_ARC,files={
            'rendiconto-v272.json':sha(encoded(latest)),'conoscenza-v272.json':sha(add_bytes)}))
    for name,value in [('rendiconto-v272.json',encoded(latest)),('conoscenza-v272.json',add_bytes),('custodia.json',receipt)]:
        save(ROOT/name,value)
    print(json.dumps(dict(offline=offline,axes=sorted(observed),coverage=latest['coverage'])))

def archive():
    paths=[ROOT/n for n in OUTPUT_NAMES]
    paths.extend(sorted((ROOT/'fonti').glob('*.json')))
    paths.append(ROOT/'fonti'/'README.md')
    archive_path=ROOT/'BKL046-rendiconto-v272.zip'
    with ZipFile(archive_path,'x',compression=ZIP_DEFLATED) as z:
        for path in paths:
            z.write(path,path.relative_to(ROOT).as_posix())
    raw=archive_path.read_bytes()
    destination=H/archive_path.name
    save(destination,raw)
    assert destination.read_bytes()==raw
    with ZipFile(destination) as z:
        assert len(z.namelist())==len(paths) and z.testzip() is None
        for path in paths:
            assert z.read(path.relative_to(ROOT).as_posix())==path.read_bytes()
    print(json.dumps(dict(archiveSha256=sha(raw),members=len(paths))))

def publish():
    assert gh(f'repos/{REPO}/branches/{BRANCH}')['commit']['sha']==HEAD
    paths={f'{OUT}/{name}':(ROOT/name).read_bytes() for name in OUTPUT_NAMES}
    payload=dict(branch=dict(repositoryNameWithOwner=REPO,branchName=BRANCH),expectedHeadOid=HEAD,
        message=dict(headline='docs(BKL-046): reconcile the radial sky sensitivity evidence'),
        fileChanges=dict(additions=[dict(path=k,contents=b64encode(v).decode()) for k,v in paths.items()]))
    query='mutation($input:CreateCommitOnBranchInput!){createCommitOnBranch(input:$input){commit{oid url}}}'
    commit=gh('graphql','--input','-',body=encoded(dict(query=query,variables=dict(input=payload))))['data']['createCommitOnBranch']['commit']
    for path,raw in paths.items():
        remote=gh(f"repos/{REPO}/contents/{path}?ref={commit['oid']}")
        assert remote['encoding']=='base64' and b64decode(remote['content'])==raw,path
    print(json.dumps(dict(commit=commit,verifiedFiles=len(paths))))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['online','offline','archive','publish'])
    action=parser.parse_args().action
    if action in ('online','offline'):
        reconcile(action=='offline')
    elif action=='archive':
        archive()
    else:
        publish()
