'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');

const workspace=path.dirname(__dirname);
const baselineFile=path.join(workspace,'BKL046-051-R4-Baseline-Installazione-20261209','riscontro.json');
const common=path.join(workspace,'BKL046-051-Common-F06-Custody-Rebind-20261209');
const preparer=path.join(workspace,'BKL051-F06-PREPARE-Durata-Intera-20261209','prepara-current.cjs');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const pin=/^[a-f0-9]{64}$/;
const registryId='HKLM:RegistryIdentity';

function exact(file,digest,max=1048576) {
    const info=fs.lstatSync(file);
    assert(info.isFile()&&info.nlink===1&&info.size>0&&info.size<=max,'R4_TRANSITION_ARTIFACT_TYPE');
    const raw=fs.readFileSync(file);
    assert(raw.length===info.size&&(!digest||sha(raw)===digest),'R4_TRANSITION_ARTIFACT_PIN');
    return raw;
}

function manifest(input) {
    const base=JSON.parse(exact(baselineFile,'4b465cf1b043a1daf8a9032480d5795e11fbe7de1128578c7130a93841fac403'));
    exact(preparer,'0ca7ae3d11cb056a3b49da6346dfe207b657545f4e63c5d8c9f6c3a03c19dca1');
    const verified=require(preparer).assemble({candidate:common,
        authorityDirectory:input.authorityDirectory,attestedTrustSha256:input.commonTrustSha256,
        f06SubjectFile:input.f06SubjectFile,attestedF06SubjectSha256:input.f06SubjectSha256,
        attestedCommonSubjectSha256:input.commonSubjectSha256});
    const bytes=new Map();
    for (const row of base.publicationInventory) {
        const leaf=row.relativePath;
        assert(!path.isAbsolute(leaf)&&!leaf.includes('..')&&!leaf.startsWith('state/'),'R4_TRANSITION_RELATIVE_PATH');
        const source=leaf==='MANIFEST-R4.json'?path.join(common,'MANIFEST-R4.proposto.json'):path.join(common,'pacchetto',leaf);
        bytes.set(leaf,exact(source,row.candidateSha256));
    }
    const current=JSON.parse(verified.current);
    const arb=exact(path.join(input.authorityDirectory,'COMMON-ARB.json'),current.reviews['COMMON-ARB.json'].sha256);
    const rq=exact(path.join(input.authorityDirectory,'COMMON-RQ.json'),current.reviews['COMMON-RQ.json'].sha256);
    const oldSubject=JSON.parse(exact(path.join(common,'COMMON-SUBJECT.proposto.json'),base.subjectSha256));
    const subject=Buffer.from(JSON.stringify({...oldSubject,f06SubjectSha256:input.f06SubjectSha256}));
    // Both source subjects use sorted canonical keys; this replacement does not change order.
    assert.equal(sha(subject),input.commonSubjectSha256,'R4_TRANSITION_COMMON_SUBJECT');
    bytes.set('COMMON-SUBJECT.json',subject);
    bytes.set('COMMON-ARB.json',arb);
    bytes.set('COMMON-RQ.json',rq);
    bytes.set(registryId,verified.machinePolicy);
    bytes.set('CURRENT.json',verified.current);
    const order=[...base.publicationInventory.filter(row=>row.status==='missing').map(row=>row.relativePath).sort(),
        'COMMON-SUBJECT.json','COMMON-ARB.json','COMMON-RQ.json','original-parent-adapter.cjs','coordinator.py',
        'MANIFEST-R4.json',registryId,'CURRENT.json'];
    assert.equal(order.length,bytes.size,'R4_TRANSITION_ORDER_LENGTH');
    assert.equal(new Set(order).size,bytes.size,'R4_TRANSITION_ORDER_DUPLICATE');
    const steps=order.map(id=>({id,before:base.previousFiles[id]?.sha256??null,after:sha(bytes.get(id))}));
    return {steps,bytes,common:verified.summary};
}

function classify(steps, observed,{lockReadonly,activeRecord,lockIdentityMatches}) {
    assert(steps.length>0&&observed.size===steps.length,'R4_TRANSITION_OBSERVATION_SCOPE');
    if (!lockIdentityMatches||activeRecord) return {state:'REFUSE_STATE_IDENTITY_OR_RESERVATION'};
    let prefix=0, pending=false;
    for (const row of steps) {
        const value=observed.get(row.id);
        if (value===row.after) {
            if (pending) return {state:'REFUSE_OUT_OF_ORDER',artifact:row.id};
            prefix++;
        } else if (value===row.before) pending=true;
        else return {state:'REFUSE_UNKNOWN_BYTES',artifact:row.id};
    }
    if (prefix===0&&!lockReadonly) return {state:'ORIGINAL_READBACK',prefix};
    if (!lockReadonly) return {state:'REFUSE_UNPROTECTED_TRANSITION',prefix};
    if (prefix===steps.length) return {state:'COMPLETE_BYTES_REOPEN_REQUIRES_AUTHORITY',prefix};
    return {state:'PROTECTED_PREFIX_REQUIRES_REVIEWED_RECOVERY',prefix,next:steps[prefix].id};
}

module.exports={manifest,classify};
