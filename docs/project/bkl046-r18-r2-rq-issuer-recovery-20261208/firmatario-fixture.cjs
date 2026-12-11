'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const vm=require('node:vm');

const source='O:\\BKL046-R18-R2-Emittente-Firme-Comuni-20261208\\emittente.cjs';
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const bytes=fs.readFileSync(source);
assert.equal(hash(bytes),'62b92df9181ec56b3f5883a33d5a819d71370a813ff05c3fd1572c1e2d7d9768');
const env={exports:{}};
vm.runInNewContext(bytes.toString('utf8'),{module:env,Buffer,require,process,Date},{filename:source});
const [action, root] = process.argv.slice(1);
const SCOPE='DSG_PI_COMMON_COORDINATOR_R18_R2';
const SUBJECT='accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478';
const MANIFEST='cd021f71c4809c836b8c6f294f2784c67d31575b95a348d299202e91eb23fab2';
const ARB='f9c675d2b78f5b9fa3bb4c892d52d8f119235ea0983faa73b3f9548e7480dcc2';
const RQ='6395a7ccae4f30d2380b9f4b9bffb77b4fdaefd637f95af6495c72e710dfa0cf';
const encode=obj=>Buffer.from(JSON.stringify(obj,Object.keys(obj).sort()));
const fixture=path.join(root,'fixture.json');
const now=Date.parse('2026-12-08T20:00:00.000Z');

function authority(role, policyPin, arbReceipt) {
    const data={protocol:'DSG_R4_COMMON_ISSUE_AUTHORITY_V1',scope:SCOPE,role,
        decision:'APPROVED',subjectSha256:SUBJECT,manifestSha256:MANIFEST,
        trustSha256:policyPin,technicalReviewSha256:role==='RQ'?RQ:ARB,
        validFromUtc:'2026-12-08T19:00:00.000Z',validUntilUtc:'2026-12-08T21:00:00.000Z'};
    if (role==='RQ') data.signedArbSha256=arbReceipt;
    return encode(data);
}

function bind(role,policy,decision,sign) {
    return env.exports.prepareIssuer({role,policyRaw:policy,trustedPolicySha256:hash(policy),
        trustedDecisionSha256:hash(decision),protectedOutputRoot:root,clock:()=>now,signWithRoleKey:sign});
}

function create() {
    const arb=crypto.generateKeyPairSync('ed25519'), rq=crypto.generateKeyPairSync('ed25519');
    const wire=key=>key.export({type:'spki',format:'der'}).toString('base64');
    const policy=encode({protocol:'DSG_R4_COMMON_REVIEW_TRUST_V1',scope:SCOPE,
                         arbPublic:wire(arb.publicKey),rqPublic:wire(rq.publicKey)});
    const request=authority('ARB',hash(policy));
    const prior=bind('ARB',policy,request,body=>crypto.sign(null,body,arb.privateKey))(request);
    assert.equal(prior.status,'PUBLISHED');
    fs.writeFileSync(fixture,JSON.stringify({policy:policy.toString('base64'),
        arbReceiptSha256:prior.receiptSha256,batch:prior.batchSha256,
        rqPrivate:rq.privateKey.export({format:'pem',type:'pkcs8'})}),{flag:'wx'});
}

function syncWrite(file,raw,mode) {
    const handle=fs.openSync(file,mode);
    try {
        fs.writeFileSync(handle,raw);
        fs.fsyncSync(handle);
    } finally { fs.closeSync(handle); }
}

function pause(checkpoint) {
    syncWrite(path.join(root,'ready.json'), JSON.stringify({pid:process.pid,checkpoint}),'wx');
    const stopAt=Date.now()+15000;
    const view=new Int32Array(new SharedArrayBuffer(4));
    while (!fs.existsSync(path.join(root,'continue'))) {
        if (Date.now()>=stopAt) throw Error('FIXTURE_SIGNER_DEADLINE');
        Atomics.wait(view,0,0,25);
    }
}

function issue(mode) {
    const material=JSON.parse(fs.readFileSync(fixture,'utf8'));
    const policy=Buffer.from(material.policy,'base64');
    const decision=authority('RQ',hash(policy),material.arbReceiptSha256);
    const issuer=bind('RQ',policy,decision,content => {
        const reservation=encode({schema:'BKL046_R18_RQ_FIXTURE_SIGNING_INTENT_V1',
            batch:material.batch, role:'RQ', bodySha256:hash(content), decisionSha256:hash(decision)});
        try {
            syncWrite(path.join(root,'rq',material.batch+'.intent'),reservation,'wx');
        } catch (error) {
            if (error.code==='EEXIST') throw Error('RQ_SIGNING_INTENT_PRESENT');
            throw error;
        }
        if (mode==='before-sign') pause(mode);
        const sig=crypto.sign(null,content,material.rqPrivate);
        syncWrite(path.join(root,'invocations.log'),process.pid+'\n','a');
        if (mode==='after-sign' || mode==='held') pause(mode);
        return sig;
    });
    let result;
    try {
        result=issuer(decision);
    } catch (error) {
        if (error.message!=='RQ_SIGNING_INTENT_PRESENT') throw error;
        result={status:'SIGNING_OUTCOME_UNCERTAIN',hold:true,retryAllowed:false};
    }
    if (mode==='held') {
        syncWrite(path.join(root,'published.json'),JSON.stringify(result),'wx');
    }
    process.stdout.write(JSON.stringify(result)+'\n');
}

if (action==='prepare') create();
else {
    assert(['held','issue','before-sign','after-sign'].includes(action),'FIXTURE_ACTION');
    issue(action);
}