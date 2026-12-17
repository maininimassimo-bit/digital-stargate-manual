'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {createCommonReviewAssembler}=require('./common_review.cjs');
const {prepareCommonCandidate}=require('./protected_entry.cjs');

const candidate='O:/BKL046-API-probe-R4-Soggetto-Comune-R18-R2-20261208';
const technical='O:/BKL046-API-probe-R4-Revisioni-Comune-R18-R2-20261208';
const authority='O:/BKL046-API-probe-R4-Launcher-Persistente-R18-20261208/coordinator_authority.cjs';
const authorityPin='55ac09039d75287b7d8b8a29658b16b1b597b9d7f4ce601c6e5b40f3a00f1cb9';
const common='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/';
const handoffPath='O:/dsg-shared-runtime-v3/fixture-r18-common-authority/handoff.cjs';
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const pin=(file,raw)=>({path:file,byteLength:raw.length,sha256:hash(raw)});

function canonical(value) {
    if(Array.isArray(value))return '['+value.map(canonical).join(',')+']';
    if(value!==null&&typeof value==='object')return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
    return JSON.stringify(value);
}
const bytes=value=>Buffer.from(canonical(value));
function sign(body, signer){
    return bytes({body,signature:crypto.sign(null,bytes(body),signer.privateKey).toString('base64')});
}

const scope='DSG_PI_COMMON_COORDINATOR_R18_R2';
const arb=crypto.generateKeyPairSync('ed25519'), rq=crypto.generateKeyPairSync('ed25519');
const foreign=crypto.generateKeyPairSync('ed25519');
const pub=key=>key.publicKey.export({type:'spki',format:'der'}).toString('base64');
const policy={protocol:'DSG_R4_COMMON_REVIEW_TRUST_V1',scope,arbPublic:pub(arb),rqPublic:pub(rq)};
const rawPolicy=bytes(policy), policyPin=hash(rawPolicy);
const subjects={subjectRaw:fs.readFileSync(path.join(candidate,'soggetto.json')),
    manifestRaw:fs.readFileSync(path.join(candidate,'MANIFEST-R4.proposto.json')),
    currentDraftRaw:fs.readFileSync(path.join(candidate,'CURRENT.proposto.json')),
    technicalArbRaw:fs.readFileSync(path.join(technical,'ARB-tecnica-r2.json')),
    technicalRqRaw:fs.readFileSync(path.join(technical,'RQ-tecnica-r2.json')),
    binaries:Object.fromEntries(['coordinator.py','original-parent-adapter.cjs','handoff.cjs']
        .map(name=>[name,fs.readFileSync(path.join(candidate,name))]))
};
const body={protocol:'DSG_R4_COMMON_SIGNED_REVIEW_V1',scope,decision:'APPROVED',
    subjectSha256:hash(subjects.subjectRaw),manifestSha256:hash(subjects.manifestRaw)};
const arbBody={...body,role:'ARB',technicalReviewSha256:hash(subjects.technicalArbRaw)};
const signedArbRaw=sign(arbBody,arb);
const rqBody={...body,role:'RQ',technicalReviewSha256:hash(subjects.technicalRqRaw),signedArbSha256:hash(signedArbRaw)};
const signedRqRaw=sign(rqBody,rq);
const input={...subjects,signedArbRaw,signedRqRaw};
const assemble=createCommonReviewAssembler(rawPolicy,policyPin);
const checks=[];
function run(name,exercise){
    exercise();
    checks.push(name);
}
function reject(name,exercise,error){
    run(name,()=>assert.throws(exercise,error));
}

function checkLauncherIndex(files){
    const raw=fs.readFileSync(authority);
    assert.equal(hash(raw),authorityPin);
    const module={exports:{}};
    vm.runInThisContext('(function(module,require){'+raw.toString('utf8')+'\n})')(module,id=>{
        assert.equal(id,'node:vm');
        return vm;
    });
    const mount=new Map(Object.entries(files).map(([name,value])=>[common+name,value]));
    mount.set(handoffPath,files['handoff.cjs']);
    const runtime=fs.readFileSync(python);
    assert.equal(hash(runtime),'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d');
    mount.set(python,runtime);
    const rows=['CURRENT.json','MANIFEST-R4.json','ARB-R4.md','RQ-R4.md','coordinator.py','original-parent-adapter.cjs']
        .map(name=>pin(common+name,files[name]));
    const handoff=pin(handoffPath,files['handoff.cjs']);
    const host={fs:{readFileSync(file){
        assert(mount.has(file)&&!file.includes('/state/'),file);
        return mount.get(file);
    }},crypto,cp:{spawn(){assert.fail('Process launch during index check');}}};
    const coordinator=module.exports.createCoordinatorAuthority(host,
        {common:rows,handoff,lock:['1','a'.repeat(32)],python:pin(python,runtime)});
    coordinator.check({rows:[...rows,handoff]});
}

run('dual signed fixture assembles the exact common candidate and verifies at launcher preflight',()=>{
    const first=assemble(input), second=assemble(input);
    assert.deepEqual(first,second);
    assert.equal(first.signedArbSha256,hash(signedArbRaw));
    assert.equal(first.signedRqSha256,hash(signedRqRaw));
    const current=JSON.parse(first.files['CURRENT.json']);
    assert.equal(current.state,'COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS');
    assert.equal(current.reviewedGuardianSha256,hash(first.files['coordinator.py']));
    for(const [role,raw] of [['ARB',signedArbRaw],['RQ',signedRqRaw]]){
        const name=role+'-R4.md';
        const document=first.files[name].toString('utf8');
        assert(document.includes(raw.toString('utf8')));
        assert.equal(current.reviews[name].sha256,hash(first.files[name]));
    }
    assert.deepEqual(first.files['MANIFEST-R4.json'],subjects.manifestRaw);
    checkLauncherIndex(first.files);
});

reject('unattested entry rejects the otherwise valid pair',()=>prepareCommonCandidate(rawPolicy,input),/TRUST_ANCHOR_REQUIRED/);
reject('foreign policy digest',()=>createCommonReviewAssembler(rawPolicy,'0'.repeat(64)),/TRUST_POLICY_PIN/);
const same=bytes({...policy,rqPublic:policy.arbPublic});
reject('identical reviewer keys',()=>createCommonReviewAssembler(same,hash(same)),/INDEPENDENT_KEYS_AND_SCOPE/);
reject('technical ARB report provided instead of a signed receipt',
       ()=>assemble({...input,signedArbRaw:bytes(JSON.parse(input.technicalArbRaw))}),/F06_AUTHORITY_FIELDS/);
reject('foreign ARB signer',()=>assemble({...input,signedArbRaw:sign(arbBody,foreign)}),/F06_AUTHORITY_SIGNATURE/);
reject('blocked ARB',()=>assemble({...input,signedArbRaw:sign({...arbBody,decision:'BLOCKED'},arb)}),/SIGNED_SCOPE_ARB/);
reject('ARB signed for a foreign subject',
       ()=>assemble({...input,signedArbRaw:sign({...arbBody,subjectSha256:'0'.repeat(64)},arb)}),/SIGNED_SCOPE_ARB/);
reject('RQ signed for a foreign manifest',
       ()=>assemble({...input,signedRqRaw:sign({...rqBody,manifestSha256:'0'.repeat(64)},rq)}),/SIGNED_SCOPE_RQ/);
reject('RQ references a different signed ARB receipt',
       ()=>assemble({...input,signedRqRaw:sign({...rqBody,signedArbSha256:'0'.repeat(64)},rq)}),/SIGNED_RQ_ARB_LINK/);
reject('edited technical RQ evidence',()=>assemble({...input,technicalRqRaw:Buffer.from('{}')}),/TECHNICAL_PIN_RQ/);
reject('edited manifest',()=>assemble({...input,manifestRaw:Buffer.from('[]')}),/MANIFEST_PIN/);
reject('edited CURRENT draft',()=>assemble({...input,currentDraftRaw:Buffer.from('{}')}),/CURRENT_PIN/);
reject('edited custodian',()=>assemble({...input,binaries:{...input.binaries,'coordinator.py':Buffer.from('fixture')}}),
       /CANDIDATE_PIN:coordinator.py/);
reject('alternate subject file',()=>assemble({...input,subjectRaw:Buffer.from('{}')}),/SUBJECT_PIN/);

console.log(JSON.stringify({schema:'BKL046_R18_R2_COMMON_REVIEW_ASSEMBLY_V1',subjectSha256:body.subjectSha256,checks,
    fixtureKeysEphemeral:true,productionTrustAttested:false,productionFilesWritten:false,
    canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false},null,2));
