'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const crypto=require('node:crypto');
const path=require('node:path');
const vm=require('node:vm');
const [action, root, anchor] = process.argv.slice(1);
const keyPath=path.join(root,'witness-fixture.pem');
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const scope='DSG_PI_COMMON_COORDINATOR_R18_R2';
const subjectSha256='accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478';
const manifestSha256='cd021f71c4809c836b8c6f294f2784c67d31575b95a348d299202e91eb23fab2';
const reviews={ARB:'f9c675d2b78f5b9fa3bb4c892d52d8f119235ea0983faa73b3f9548e7480dcc2',
    RQ:'6395a7ccae4f30d2380b9f4b9bffb77b4fdaefd637f95af6495c72e710dfa0cf'};

function verify(raw, launch, observation) {
    const source=fs.readFileSync('O:\\BKL046-API-probe-R4-Autorita-Comune-R18-R2-20261208\\common_review.cjs');
    assert.equal(hash(source),'e0c4e39e839a9bc3951f1a77d451304463b272b9a916a7dcf65b9d16a655f8f6');
    const box={exports:{}};
    vm.runInNewContext(source.toString()+'\nmodule.exports={canonical,decode,fields,key,signed};',
        {module:box,Buffer,require});
    const {canonical,decode,fields,key,signed}=box.exports;
    const wire=entry=>Buffer.from(canonical(entry));
    const rawContext=fs.readFileSync(path.join(root,'public-context.json'));
    assert.equal(hash(rawContext),anchor,'WITNESS_CONTEXT_DRIFT');
    const context=JSON.parse(rawContext);
    const policyRaw=Buffer.from(context.policy,'base64');
    const policy=decode(policyRaw);
    fields(policy,['protocol','scope','arbPublic','rqPublic']);
    assert.equal(policy.protocol,'DSG_R4_COMMON_REVIEW_TRUST_V1');
    assert.equal(policy.scope,scope);
    assert.equal(new Set([policy.arbPublic,policy.rqPublic,context.witness,context.custodian]).size,4);
    const custody=(()=>{
    const file=path.join(path.dirname(root),'custodia-avvio.cjs');
    const raw=fs.readFileSync(file);
    assert.equal(hash(raw),'6457c5f86eb1d9fb0b54d4da2da0ccb35bd575f82b1c216c731c92c1063bbb4a');
    const box={exports:{}};
    vm.runInNewContext(raw.toString('ascii'),{module:box,Buffer,require,process},{filename:file});
    return box.exports;
})();
    for (const publicKey of [policy.arbPublic,policy.rqPublic,context.witness,context.custodian]) {
        custody.publicKeyExact(publicKey);
    }
    custody.verify(launch,context.custodian,JSON.parse(observation));
    const trustSha256=hash(policyRaw);
    const batchSha256=hash(wire({scope,subjectSha256,manifestSha256,trustSha256}));
    assert.equal(batchSha256,context.batch);
    const arb=fs.readFileSync(path.join(root,'arb',batchSha256+'.json'));
    const arbReceiptSha256=hash(arb);
    assert.equal(arbReceiptSha256,context.arbReceiptSha256);
    const review=role=>({protocol:'DSG_R4_COMMON_SIGNED_REVIEW_V1',scope,role,
        decision:'APPROVED',subjectSha256,manifestSha256,technicalReviewSha256:reviews[role]});
    assert(wire(signed(arb,key(policy.arbPublic))).equals(wire(review('ARB'))),'WITNESS_ARB_SCOPE');
    const body={...review('RQ'),signedArbSha256:arbReceiptSha256};
    const decisionRaw=Buffer.from(context.decision,'base64');
    const decision=decode(decisionRaw);
    const {validFromUtc,validUntilUtc}=decision;
    const expectedDecision={...body,protocol:'DSG_R4_COMMON_ISSUE_AUTHORITY_V1',trustSha256,validFromUtc,validUntilUtc};
    assert(wire(expectedDecision).equals(decisionRaw),'WITNESS_DECISION_SCOPE');
    const asTime=text=>{
        const epoch=Date.parse(text);
        assert(typeof text==='string' && Number.isFinite(epoch) && new Date(epoch).toISOString()===text);
        return epoch;
    };
    const recordedAtUtc='2026-12-08T20:00:00.000Z';
    const now=asTime(recordedAtUtc);
    assert(asTime(validFromUtc)<=now && now<asTime(validUntilUtc),'WITNESS_DECISION_WINDOW');
    const expected={protocol:'DSG_R4_COMMON_SIGNED_INTENT_V1',scope,role:'RQ',phase:'BEFORE_SIGN',
        subjectSha256,manifestSha256,batchSha256,bodySha256:hash(wire(body)),decisionSha256:hash(decisionRaw),
        arbReceiptSha256,trustSha256,recordedAtUtc};
    assert(raw.equals(wire(expected)),'WITNESS_INTENT_DIFFERS');
    return context.witness;
}

if (action==='prepare') {
    const pair=crypto.generateKeyPairSync('ed25519');
    fs.writeFileSync(keyPath,pair.privateKey.export({format:'pem',type:'pkcs8'}),{flag:'wx'});
    process.stdout.write(pair.publicKey.export({format:'der',type:'spki'}).toString('base64'));
} else {
    assert.equal(action,'attest');
    const raw=fs.readFileSync(0);
    assert(raw.length>0&&raw.length<=4096);
    assert.equal(process.argv.length,6,'WITNESS_SIGNED_CUSTODY_REQUIRED');
    const launch=Buffer.from(process.argv[4],'base64');
    assert.equal(launch.toString('base64'),process.argv[4],'WITNESS_CUSTODY_ENCODING');
    const witness=verify(raw,launch,process.argv[5]);
    const pem=fs.readFileSync(keyPath);
    try {
        assert.equal(crypto.createPublicKey(pem).export({format:'der',type:'spki'}).toString('base64'),witness);
        const sig=crypto.sign(null,raw,pem).toString('base64');
        const intent=Buffer.concat([Buffer.from('{"body":'),raw,Buffer.from(',"signature":"'+sig+'"}')]);
        const bundle=(()=>{
    const file=path.join(path.dirname(root),'recupera-custodia.cjs');
    const raw=fs.readFileSync(file);
    assert.equal(hash(raw),'08a85c404cdf385aee30a470d7a58ed261023a1d33426674dc0b870358ddb117');
    const box={exports:{}};
    vm.runInNewContext(raw.toString('ascii'),{module:box,Buffer,require},{filename:file});
    return box.exports;
})();
        const sealed=bundle.prepare(intent,launch,anchor,body=>crypto.sign(null,body,pem));
        process.stdout.write(sealed);
    } finally { pem.fill(0); }
}