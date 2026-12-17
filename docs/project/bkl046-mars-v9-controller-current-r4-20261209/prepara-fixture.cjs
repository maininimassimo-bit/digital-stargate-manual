'use strict';

const assert=require('node:assert/strict'), crypto=require('node:crypto'),fs=require('node:fs');
const os=require('node:os'),path=require('node:path');
const {propose}=require(path.resolve(process.argv[6]));
const composerFile=path.resolve(process.argv[4]);
const subjectFile=path.resolve(process.argv[5]);
const {assemble}=require(composerFile);

const [candidate,stage]=process.argv.slice(2,4);
const  sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const canon=value=>Array.isArray(value)?'['+value.map(canon).join(',')+']':
    value!==null&&typeof value==='object'?'{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+canon(value[key])).join(',')+'}':
    JSON.stringify(value);
const encode=value=>Buffer.from(canon(value));

const pairs=Array.from({length:3},()=>crypto.generateKeyPairSync('ed25519'));
const pub=i=>pairs[i].publicKey.export({format:'der',type:'spki'}).toString('base64');
const sign=(body,i)=>encode({body,signature:crypto.sign(null,encode(body),pairs[i].privateKey).toString('base64')});
const trust=encode({protocol:'DSG_R4_R11_F06_COMMON_TRUST_V1',arbPublic:pub(0),rqPublic:pub(1)});
const subjectRaw=fs.readFileSync(path.join(stage,'COMMON-SUBJECT.fixture.json'));
const f06SubjectFile=path.join(stage,'review-subject.json');
const f06Pin=sha(fs.readFileSync(f06SubjectFile));
const oldPin=sha(fs.readFileSync(path.join(candidate,'COMMON-SUBJECT.proposto.json')));
const subject=JSON.parse(subjectRaw);
const shared={protocol:'DSG_R4_R11_F06_COMMON_SIGNED_REVIEW_V1',subjectSha256:sha(subjectRaw),
    manifestSha256:subject.manifestSha256,decision:'APPROVED'};
const arb=sign({...shared,role:'ARB'},0);
const rqBody={...shared,role:'RQ',arbSha256:sha(arb)};
const rq=sign(rqBody,1);
const authorityDirectory=fs.mkdtempSync(path.join(os.tmpdir(),'r4-prepare-fixture-'));
try{
    const write=(name,raw)=>fs.writeFileSync(path.join(authorityDirectory,name),raw);
    write('COMMON-TRUST.json',trust);
    write('COMMON-ARB.json',arb);
    const open=(pin=sha(trust), overrides={})=>assemble({
        candidate,authorityDirectory,attestedTrustSha256:pin,f06SubjectFile,
        attestedF06SubjectSha256:f06Pin,attestedCommonSubjectSha256:sha(subjectRaw),...overrides,
    });
    assert.throws(()=>open(sha(trust),{attestedCommonSubjectSha256:oldPin}), /R4_PREPARE_STALE_BASELINE/);
    assert.throws(()=>open(sha(trust),{attestedCommonSubjectSha256:'0'.repeat(64)}), /R4_PREPARE_COMMON_SUBJECT_PIN/);
    assert.throws(()=>open(sha(trust),{attestedF06SubjectSha256:'0'.repeat(64)}), /R4_PREPARE_FILE_PIN/);
    assert.throws(()=>open('0'.repeat(64)),/R4_PREPARE_FILE_PIN/);
    assert.throws(()=>open(),{code:'ENOENT'});
    write('COMMON-RQ.json',sign(rqBody,0));
    assert.throws(()=>open(),/R4_COMMON_SIGNATURE:RQ/);
    write('COMMON-RQ.json',sign({...rqBody,arbSha256:'0'.repeat(64)},1));
    assert.throws(()=>open(),/R4_COMMON_REVIEW_SCOPE:RQ/);
    write('COMMON-RQ.json',sign({...rqBody,subjectSha256:'0'.repeat(64)},1));
    assert.throws(()=>open(),/R4_COMMON_REVIEW_SCOPE:RQ/);
    write('COMMON-RQ.json',rq);
    const oldArb=sign({...shared,role:'ARB',subjectSha256:oldPin},0);
    write('COMMON-ARB.json',oldArb);
    write('COMMON-RQ.json',sign({...rqBody,subjectSha256:oldPin,arbSha256:sha(oldArb)},1));
    assert.throws(()=>open(),/R4_COMMON_REVIEW_SCOPE:ARB/);
    write('COMMON-ARB.json',arb);
    write('COMMON-RQ.json',rq);
    const runtime={path:String.raw`C:\Program Files\DSG-MARS-v12-Signer\python\python.exe`,
        sha256:'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'};
    const f06Binding={candidate,authorityDirectory,attestedTrustSha256:sha(trust),f06SubjectFile,
        attestedF06SubjectSha256:f06Pin,attestedCommonSubjectSha256:sha(subjectRaw)};
    const request={composerFile,subjectFile,runtime,f06Binding};
    const a=propose(request),b=propose(request);
    assert.throws(()=>propose({...request,runtime:{...runtime,sha256:'0'.repeat(64)}}),/MARS_REBIND_RUNTIME_PIN/);
    assert(a.proposal.equals(b.proposal));
    assert.deepEqual(a.argv.slice(5,11),['--milestone','BKL-046','--operation',
        'BKL046_MARS_ZTF_ORIENTATION_ONLY','--guardian','--identity-v2']);
    assert.equal(a.argv.at(-1),a.summary.currentSha256);
    assert(a.argv.includes('--registry-current-sha256'));
    assert(!a.argv.includes('--launch-custody-v1'));
    assert(!a.summary.authorizesAdmission);
    assert.throws(()=>propose({...request,subjectFile:f06SubjectFile}),/MARS_REBIND_PREVIOUS_SUBJECT_PIN/);
    write('COMMON-ARB.json',oldArb);
    assert.throws(()=>propose(request),/R4_COMMON_REVIEW_SCOPE:ARB/);
    write('COMMON-ARB.json',arb);
    const result=open(),repeat=open();
    const out=path.resolve(process.argv[7]);
    for (const [name, raw] of [
        ['proposal.json',a.proposal],['CURRENT.json',result.current],
        ['MANIFEST-R4.json',fs.readFileSync(path.join(candidate,'MANIFEST-R4.proposto.json'))],
        ['coordinator.py',fs.readFileSync(path.join(candidate,'pacchetto','coordinator.py'))],
        ['original-parent-adapter.cjs',fs.readFileSync(path.join(candidate,'pacchetto','original-parent-adapter.cjs'))]
    ]) fs.writeFileSync(path.join(out,name),raw,{flag:'wx'});
    assert(result.current.equals(repeat.current)&&result.machinePolicy.equals(repeat.machinePolicy));
    const current=JSON.parse(result.current),policy=JSON.parse(result.machinePolicy);
    assert.equal(current.state,'COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS');
    assert.equal(current.reviews['COMMON-ARB.json'].sha256,sha(arb));
    assert.equal(current.reviews['COMMON-RQ.json'].sha256,sha(rq));
    assert.equal(sha(result.current),policy.currentSha256);
    assert.deepEqual(policy.stateChain,current.archiveObserver.stateIds);
    assert.deepEqual(policy.lock,current.archiveObserver.lockId);
    assert.equal(result.summary.filesVerified,17);
    assert.equal(result.summary.authorizesDeployment,false);
    console.log(JSON.stringify({signatureChainVerified:true,unsignedOrMissingRqRejected:true,foreignTrustRejected:true,
        wrongKeyRejected:true,inconsistentArbLinkRejected:true,wrongSubjectRejected:true,
        staleBaselineRejected:true,oldSignedChainRejected:true,wrongF06AndCommonPinsRejected:true,marsProposal:a.summary,commandWitness:a.argv.slice(5),wrongRuntimePinRejected:true,oldMarsSubjectMismatchRejected:true,historicalCommonReviewsRejectedByProposal:true,outputRepeatMatches:true,registryPolicyMatchesCurrent:true,verifiedFiles:result.summary.filesVerified,
        canonicalStateAccessed:false,registryWritten:false,admissionRequested:false,pixInsightStarted:false}));
}finally{
    fs.rmSync(authorityDirectory,{recursive:true,force:true});
}




