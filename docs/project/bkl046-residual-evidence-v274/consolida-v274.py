"""Reconcile the prospective DECam and GaiaXPy records into the v273 ledger."""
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
HEAD='65c305262a982fb0162fb5327eaf432f59d667b5'
BASE='f962bd9ae0e1d36c39f4823e020f36be997ff6e0'
OUT='docs/project/bkl046-residual-evidence-v274'
PARENT_ARC='fa57450b13b924fcb1474ddb0fdd14749ed115c96e2be0503eca3e945bd756fa'
BLOBS={'rendiconto':'52e0987c243d26d0853d63af25dee39b9334e5ca',
       'conoscenza':'dff6815d85d2ded12f77af38cceacc43c2f1b21c'}
OUTPUT_NAMES=('README.md','consolida-v274.py','rendiconto-v274.json','conoscenza-v274.json','custodia.json')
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



ARCHIVES={
    'rule':('BKL046-DECam-astensione-affine-v1.zip','protocollo.json',
        'c204d30e4f803f02e4ad992c1c492969678b1a707bc0de59cf31179b1f5cf7d8',
        '565189a044e65644bfce37e11b0114858634184c2a12c68301842a4c482693c7'),
    'prospective':('BKL046-DECam-NGC6744-prospettica-v1.zip','ngc6744-riscontro.json',
        'a0a7c523ce393a5148e4351046b446f51c9d5b4d4082498f3759e402b5bc840c',
        '10d3fc04f84f505d52d75e2a7429facff2f852bcbc0aff75a42351be736c801c'),
    'identity':('BKL046-DECam-NGC6744-identita-S12-v1.zip','ngc6744-identita-s12.json',
        '56096d7a191e35128aee61d1d62c340fb2f1fd2a4206455416bba78320329fea',
        'd3b7b92e035a79fc577f888b821683875e74870781ba53f5a35b30284d90258b'),
}
GAIA='a52a9c5fda540636a352e8d652478cbbedbdc562508a78009d45b1f9044ddc8f'
GAIA_REVIEW='94822b069b7ffec4e51740697619519ca5b400a58fa3531a8552db17351269ea'
GAIA_PUBLIC='2918298c70a366f72e97084252b8246232e145ea'

def verified_evidence(offline):
    decam_text,decam_pin=content('docs/project/bkl046-decam-astensione-affine-v1/README.md',HEAD,offline=offline)
    gaia_text,gaia_pin=content('docs/project/bkl046-v571-historical-github-readback-v1/README.md',
        GAIA_PUBLIC,offline=offline)
    assert all(x.encode() in gaia_text for x in (GAIA,GAIA_REVIEW))
    evidence={}
    values={}
    for key,(filename,member,archive_sha,report_sha) in ARCHIVES.items():
        others=('ngc6744-replica.json',) if key=='prospective' else ()
        data=read_zip(H/filename,archive_sha,(member,*others))
        assert sha(data[member])==report_sha
        assert all(data[x]==data[member] for x in others)
        assert all(x.encode() in decam_text for x in (archive_sha,report_sha))
        values[key]=json.loads(data[member])
        evidence[key]=dict(archive=filename,archiveSha256=archive_sha,reportSha256=report_sha,publicRecord=decam_pin)

    p=values['prospective']
    rule=values['rule']
    identity=values['identity']
    assert p['protocolSha256']==evidence['rule']['reportSha256']
    assert identity['unchangedProspectiveReportSha256']==evidence['prospective']['reportSha256']
    assert not identity['originalAccepted'] and identity['receivedMd5']!=identity['expectedArchiveMd5']
    assert p['pairs']==7 and p['visits']==3 and p['pairClassifications']=={'ABSTAIN_PAIR':7}
    assert p['classifiedOccurrences']=={'ABSTAIN_INCOMPLETE':4,'ABSTAIN_FLUX':17}
    assert p['innerStatus']['COMPRESSED_TILE_UNREADABLE']==1 and p['scientificClosures']==0
    assert rule['method']['marginFraction']=='0.0065' and rule['method']['minimumApertureFluxPerStar']==400000
    zipname,_,z_sha,_=ARCHIVES['identity']
    flux=read_zip(H/zipname,z_sha,('ngc6744-diagnosi-flusso.json',))['ngc6744-diagnosi-flusso.json']
    assert sha(flux).encode() in decam_text
    bounded=json.loads(flux)
    assert bounded['priorPhotometrySha256']==evidence['prospective']['reportSha256']
    assert bounded['completeAttemptsBelowFloor']==17 and not bounded['ruleChanged']
    decam=dict(sources=evidence,minFlux=rule['method']['minimumApertureFluxPerStar'],
        marginFraction=rule['method']['marginFraction'],visits=p['visits'],pairs=p['pairs'],
        attemptedClassifications=p['classifiedOccurrences'],pairClassifications=p['pairClassifications'],
        unreadableCandidateStamps=p['innerStatus']['COMPRESSED_TILE_UNREADABLE'],
        fullSourceAccepted=False,sourceDiagnosticSha256=evidence['identity']['reportSha256'],
        fluxDiagnosticSha256=sha(flux),maxObservedWeakerStarFlux=bounded['weakerStar']['max'],
        scientificConclusion='Low or incomplete coverage under the frozen rule; chromatic contrast remains open.')

    g=(H/'BKL046-v1171-GaiaXPy-verifica-byte-v1.json').read_bytes()
    review=(H/'BKL046-v1171-rilettura-provenienza-integrativa-v2.json').read_bytes()
    assert (sha(g),sha(review))==(GAIA,GAIA_REVIEW)
    g_doc=json.loads(g)
    review_doc=json.loads(review)
    assert len(review_doc['additionalReviewUnits'])==1 and not review_doc['approvalIssued']
    assert g_doc['sourceAndInstalledFilePairsVerified']==163 and g_doc['fileMembersHashed']==326
    assert g_doc['originalAndEmbeddedReportContentEqual'] and g_doc['archivedPipReportVerified']
    assert not (g_doc['distributionDecisionIssued'] or g_doc['scientificAdmission'] or g_doc['executedClient'])
    assert g_doc['knowledgeUnit']==review_doc['additionalReviewUnits'][0]['unit']
    assert g_doc['knowledgeUnitSha256']==review_doc['additionalReviewUnits'][0]['originalSha256']
    gaia=dict(publicRecord=gaia_pin,reviewSupplementSha256=GAIA_REVIEW,verificationSha256=GAIA,
              sourceRevision=g_doc['sourceRevision'],verifiedOnlyForFilesEnumerated=163,hashesRecomputed=326,
              installationReceiptVerified=True,mixedCapsuleDistributionDecisionIssued=False,
              fullCapsuleRemoteReadbackVerified=False)
    return decam,gaia

def reconcile(offline):
    (ROOT/'fonti').mkdir(exist_ok=True)
    raw={}
    pins={}
    for kind in BLOBS:
        raw[kind],pins[kind]=content(f'docs/project/bkl046-residual-evidence-v273/{kind}-v273.json',
                                    BASE,BLOBS[kind],offline)
    archive=read_zip(H/'BKL046-rendiconto-v273.zip',PARENT_ARC,
                     tuple(f'{n}-v273.json' for n in BLOBS))
    assert all(raw[kind]==archive[f'{kind}-v273.json'] for kind in BLOBS)
    ledger,old=map(json.loads,(raw['rendiconto'],raw['conoscenza']))
    assert ledger['knowledgeSha256']==pins['conoscenza']['sha256']
    assert old['baseVersion']=='1.171' and not old['finalKnowledgeAccepted']
    assert ledger['coverage']==dict(requirements=4920,criteria=14521,ownerCriteriaOpen=19,
                     scientificAxesOpen=25,scientificFamiliesOpen=7,scientificClosures=0)
    assert len({x['id'] for x in ledger['axes']})==25 and all(x['open'] for x in ledger['axes'])
    assert len({x['id'] for x in ledger['ownerCriteria']})==19
    assert all(x['status']=='NOT_YET_SATISFIED' for x in ledger['ownerCriteria'])
    decam,gaia=verified_evidence(offline)
    axis_refs={k:v['reportSha256'] for k,v in decam['sources'].items()}
    note={
        'PSF_PIXEL/3':'Keep the abstention rule fixed and select a fresh observational sample with adequate unsaturated aperture flux.',
        'DIFFUSE_BACKGROUND/3':'Carry forward the affine model only within its tested aperture and validate on independent diffuse domains.'
    }
    axes=[]
    for row in ledger['axes']:
        if row['id'] in AXES:
            assert not ({'decamProspectiveV274','currentNextActionV274'} & row.keys())
            row=dict(row,decamProspectiveV274=axis_refs,currentNextActionV274=note[row['id']])
        axes.append(row)
    owner_ref={
        'OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03':dict(scope='prospective negative and incomplete trials',evidence=axis_refs),
        'OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05':dict(scope='negative coverage and rejected identity retained',evidence=axis_refs),
        'OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_06':dict(scope='local GaiaXPy dependency bytes reread',evidence=GAIA),
        'OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03':dict(scope='public summary identifies original records in local custody',evidence=axis_refs),
        'OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_04':dict(scope='subset dependency identity and archived installation receipt',evidence=GAIA),
        'OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_06':dict(scope='improved mixed-content inventory; distribution authorization and readback open',evidence=GAIA_REVIEW)}
    owners=[]
    for row in ledger['ownerCriteria']:
        if row['id'] in owner_ref:
            assert 'partialEvidenceV274' not in row
            row=dict(row,partialEvidenceV274=owner_ref[row['id']])
        owners.append(row)
    assert {r['id'] for r in owners if 'partialEvidenceV274' in r}==set(owner_ref)
    assert all(a=={k:v for k,v in b.items() if k!='partialEvidenceV274'} for a,b in zip(ledger['ownerCriteria'],owners,strict=True))
    assert all(a=={k:v for k,v in b.items() if k not in ('decamProspectiveV274','currentNextActionV274')}
               for a,b in zip(ledger['axes'],axes,strict=True))
    add=dict(schema='BKL046_KNOWLEDGE_ADDENDUM_V274',baseVersion=old['baseVersion'],
        parentSha256=pins['conoscenza']['sha256'],sourcePins=pins,additions=dict(decamProspective=decam,gaiaXpyProvenance=gaia),
        nativeTransition=old['nativeTransition'],delivery=old['delivery'],
        scientificClosures=0,finalKnowledgeAccepted=False)
    add_bytes=encoded(add)
    latest=dict(ledger,schema='BKL046_RESIDUAL_EVIDENCE_V274_ADDENDUM',axes=axes,ownerCriteria=owners,
        previousLedgerSha256=pins['rendiconto']['sha256'],knowledgeSha256=sha(add_bytes),
        reconciliationV274=dict(sourcePins=pins,parentArchiveSha256=PARENT_ARC,decam=decam,gaia=gaia))
    assert not latest['completeGithubTransferVerified'] and not latest['finalKnowledgeAccepted']
    receipt=encoded(dict(schema='BKL046_V274_CUSTODY_V1',parentPublication=pins,
        parentArchiveSha256=PARENT_ARC,sourceVerificationSha256=GAIA,files={
            'rendiconto-v274.json':sha(encoded(latest)),'conoscenza-v274.json':sha(add_bytes)}))
    for name,value in [('rendiconto-v274.json',encoded(latest)),('conoscenza-v274.json',add_bytes),('custodia.json',receipt)]:
        save(ROOT/name,value)
    print(json.dumps(dict(offline=offline,axes=sorted(AXES),criteriaWithPartialEvidence=len(owner_ref),coverage=latest['coverage'])))

def archive():
    paths=[ROOT/n for n in OUTPUT_NAMES]
    paths.extend(sorted(p for p in (ROOT/'fonti').iterdir() if p.is_file()))
    archive_path=ROOT/'BKL046-rendiconto-v274.zip'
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
        message=dict(headline='docs(BKL-046): reconcile prospective DECam and GaiaXPy evidence'),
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
