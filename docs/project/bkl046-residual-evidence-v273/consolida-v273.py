"""Reconcile the independent DECam controls into the v272 ledger."""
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
HEAD='ddd3bf3c125bba2e642417e9a1f58049ff84442c'
BASE='b857eb26b3d2d6f2dce54c5db66bc516ce6185ad'
OUT='docs/project/bkl046-residual-evidence-v273'
PARENT_ARC='62a3a1c08338d4d877daf039410b230f96b0aa3b6f462d8676a7ceb084909684'
BLOBS={'rendiconto':'3b9da5e1e8eb8c1817b7c7c5778bb0e9ad9886b5',
       'conoscenza':'9aed85d594bf644aabc6ad087aa3be6dfbebc47c'}
OUTPUT_NAMES=('README.md','consolida-v273.py','rendiconto-v273.json','conoscenza-v273.json','custodia.json')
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
    folder,name=path.split('/')[-2:]
    cache=ROOT/'fonti'/(folder+'-README.md' if name=='README.md' else name)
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


TESTS={
    'photometry': ('controlli-fotometria','fotometria.json','fotometria-replica.json',
        '50101ffe1a3f7d9a93effcacb55617ea9f79bc9d15c6830525b67283bf439828',
        '0eb01d4828ae9b255c8c3e96c18e4b1cceb431cddbfaa30dea16ae877c96c176',
        'controlli-indipendenti','edc8bac61d4d0ebc140b62c684630969efd266ec'),
    'sharedBands': ('PSF-fondo-fasce-comuni','riscontro.json','replica.json',
        '614ab6079209d2cbbaa239be7bd0512f087ed116d9cdf12642ac56dbcb708195',
        '283ee2a8a038b940128c6f5c74352edf8f6c7687b95c42a2da8ea24413673b86',
        'controlli-indipendenti','edc8bac61d4d0ebc140b62c684630969efd266ec'),
    'backgroundApertures': ('fondo-controlli-vuoti','riscontro.json','replica.json',
        '288f598a391278914a945cf61fde7430914ffddb3c58b3fc38787404f48dc6a8',
        'c15a4d7ac8d8525095a7d2fb7301edc7e114589eaf5af510045bfaf518bc0f8b',
        'fondo-controlli-vuoti','9e66a8999b305680cd9622f6d57de487a71cc10b'),
    'injectedWings': ('iniezione-ali','riscontro.json','replica.json',
        '6de3094b9ed3334aa75b8df8c174101899364f4f2d0b3453fed882c4735712ac',
        'eaa780789a5786f45009ec847a2b59375fbd3d22ed1c12173602fb23368ac6c6',
        'iniezione-ali',HEAD)
}

def reconciled_tests(offline):
    tests={}
    results={}
    for key,(stem,name,replica,archive_sha,report_sha,docs,commit) in TESTS.items():
        zip_name=f'BKL046-DECam-{stem}-v1.zip'
        data=read_zip(H/zip_name,archive_sha,(name,replica))
        raw=data[name]
        assert raw==data[replica] and sha(raw)==report_sha
        published,record=content(f'docs/project/bkl046-decam-{docs}-v1/README.md',commit,offline=offline)
        assert all(x.encode() in published for x in (archive_sha,report_sha)), key
        report=json.loads(raw)
        assert report['scientificClosures']==0 and not report['pixInsightStarted']
        test=dict(archiveSha256=archive_sha,reportSha256=report_sha,publicRecord=record,byteIdenticalReplica=True)
        if key=='photometry':
            test['summary']={f:dict(frozenPairs=len(r['pairs']),results=r['summary'],selectionLosses=r['innerStatus'])
                for f,r in report['fields'].items()}
        elif key=='sharedBands':
            assert report['previousReportSha256']==tests['photometry']['reportSha256']
            test['summary']={f:{m:{k:v for k,v in stats.items() if k!='repeatedPairs'}
                for m,stats in r['summary'].items() if isinstance(stats,dict)} for f,r in report['fields'].items()}
        elif key=='backgroundApertures':
            assert report['sources']['priorScienceSha256']==tests['photometry']['reportSha256']
            test['summary']={f:{k:v for k,v in r['summary'].items() if k!='byVisit'} for f,r in report['fields'].items()}
        else:
            assert report['backgroundReportSha256']==tests['backgroundApertures']['reportSha256']
            test['summary']={f:r['summary'] for f,r in report['fields'].items()}
            test['limitations']=report['input']
        tests[key]=test
        results[key]=report
    return tests,results

def reconcile(offline):
    (ROOT/'fonti').mkdir(exist_ok=True)
    raw={}
    pins={}
    for kind in BLOBS:
        raw[kind],pins[kind]=content(f'docs/project/bkl046-residual-evidence-v272/{kind}-v272.json',
                                    BASE,BLOBS[kind],offline)
    archive=read_zip(H/'BKL046-rendiconto-v272.zip',PARENT_ARC,
                     tuple(f'{n}-v272.json' for n in BLOBS))
    assert all(raw[kind]==archive[f'{kind}-v272.json'] for kind in BLOBS)
    ledger,old=map(json.loads,(raw['rendiconto'],raw['conoscenza']))
    assert ledger['knowledgeSha256']==pins['conoscenza']['sha256']
    assert old['baseVersion']=='1.171' and not old['finalKnowledgeAccepted']
    assert ledger['coverage']==dict(requirements=4920,criteria=14521,ownerCriteriaOpen=19,
                     scientificAxesOpen=25,scientificFamiliesOpen=7,scientificClosures=0)
    assert len({x['id'] for x in ledger['axes']})==25 and all(x['open'] for x in ledger['axes'])
    assert len({x['id'] for x in ledger['ownerCriteria']})==19
    assert all(x['status']=='NOT_YET_SATISFIED' for x in ledger['ownerCriteria'])
    tests,results=reconciled_tests(offline)
    assert tuple(tests['photometry']['summary'][f]['frozenPairs'] for f in ('NGC1365','M83'))==(11,4)
    for f in ('NGC1365','M83'):
        stats=results['sharedBands']['fields'][f]['summary']
        assert all(stats[m]['sameSignAllThreePairs']==0 for m in ('affineSameBands','radial'))
        background=results['backgroundApertures']['fields'][f]['summary']['byVisit']
        assert all(v['wing4to6arcsec']['radial']['medianAbsNominal']>v['wing4to6arcsec']['affine']['medianAbsNominal']
            for v in background.values())
    high=[r['summary']['400000']['models'] for r in results['injectedWings']['fields'].values()]
    high_counts={m:sum(r[m]['commonSignCorrect'] for r in high) for m in ('affine','radial')}
    assert high_counts==dict(affine=44,radial=30)
    study=dict(axes=sorted(AXES),verifiedTests=tests,highFluxSignRecovery=high_counts,
        highFluxScenarioCount=48,fieldWidePSFQualified=False,referenceCoverageQualified=False)
    next_steps={
        'PSF_PIXEL/3':'Freeze a model-selection and abstention rule on controls, then test on real stars with independent field and detector support.',
        'DIFFUSE_BACKGROUND/3':'Carry forward the affine candidate and validate the aperture-scale residual bound on independent diffuse domains.'
    }
    by_axis={
        'PSF_PIXEL/3':['photometry','sharedBands','injectedWings'],
        'DIFFUSE_BACKGROUND/3':['sharedBands','backgroundApertures','injectedWings']
    }
    successor=[]
    observed=set()
    for row in ledger['axes']:
        if row['id'] in AXES:
            assert 'decamIndependentEvidenceV273' not in row and 'currentNextActionV273' not in row
            observed.add(row['id'])
            row=dict(row,decamIndependentEvidenceV273={k:tests[k]['reportSha256'] for k in by_axis[row['id']]},
                currentNextActionV273=next_steps[row['id']])
        successor.append(row)
    assert observed==AXES
    assert all(a=={k:v for k,v in b.items() if k not in ('decamIndependentEvidenceV273','currentNextActionV273')}
               for a,b in zip(ledger['axes'],successor,strict=True))
    add=dict(schema='BKL046_KNOWLEDGE_ADDENDUM_V273',baseVersion=old['baseVersion'],
        parentSha256=pins['conoscenza']['sha256'],sourcePins=pins,additions=dict(decamIndependentControls=study),
        nativeTransition=old['nativeTransition'],delivery=old['delivery'],
        scientificClosures=0,finalKnowledgeAccepted=False)
    add_bytes=encoded(add)
    latest=dict(ledger,schema='BKL046_RESIDUAL_EVIDENCE_V273_ADDENDUM',axes=successor,
        previousLedgerSha256=pins['rendiconto']['sha256'],knowledgeSha256=sha(add_bytes),
        reconciliationV273=dict(sourcePins=pins,parentArchiveSha256=PARENT_ARC,study=study))
    assert not latest['completeGithubTransferVerified'] and not latest['finalKnowledgeAccepted']
    assert latest['ownerCriteria']==ledger['ownerCriteria']
    receipt=encoded(dict(schema='BKL046_V273_CUSTODY_V1',parentPublication=pins,
        parentArchiveSha256=PARENT_ARC,studies={k:t['archiveSha256'] for k,t in tests.items()},files={
            'rendiconto-v273.json':sha(encoded(latest)),'conoscenza-v273.json':sha(add_bytes)}))
    for name,value in [('rendiconto-v273.json',encoded(latest)),('conoscenza-v273.json',add_bytes),('custodia.json',receipt)]:
        save(ROOT/name,value)
    print(json.dumps(dict(offline=offline,axes=sorted(observed),coverage=latest['coverage'],tests=len(tests))))

def archive():
    paths=[ROOT/n for n in OUTPUT_NAMES]
    paths.extend(sorted(p for p in (ROOT/'fonti').iterdir() if p.is_file()))
    archive_path=ROOT/'BKL046-rendiconto-v273.zip'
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
        message=dict(headline='docs(BKL-046): reconcile independent DECam controls'),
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
