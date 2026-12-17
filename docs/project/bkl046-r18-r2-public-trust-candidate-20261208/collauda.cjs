'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const request=require('./richieste.cjs');

const repo='O:/BKL046-API-probe-R4-Autorita-Comune-R18-R2-20261208';
const old=JSON.parse(fs.readFileSync(path.join(__dirname,'attestazione-mars-v12.json')));
assert.equal(old.id,7456650595);
assert.equal(old.author,'maininimassimo-bit');
assert.equal(old.association,'OWNER');
assert(old.body.includes('ATTESTO LE CHIAVI BKL-046 MARS v12'));
assert(old.body.includes('prenotazione=fe07f35f-ab77-430a-87b7-a529f2187768'));
assert(!old.body.includes(request.SCOPE));
const publicRoot='C:/Program Files/DSG-MARS-v12-Signer/public';
const fingerprints={};
const publicKeys={};
for(const role of ['arb','rq']){
    const publicFile=path.join(publicRoot,role,'key.json');
    const data=JSON.parse(fs.readFileSync(publicFile));
    assert.equal(data.role,role);
    const pin=request.sha(Buffer.from(data.spki,'base64'));
    assert.equal(pin,data.spkiSha256);
    assert(old.body.includes(role+'SpkiSha256='+pin));
    publicKeys[role]=data.spki;
    fingerprints[role]=pin;
}
const proposed=request.candidatePolicy(publicKeys.arb,publicKeys.rq);
const proposedPin=request.sha(proposed);
assert.throws(()=>request.openRequests(proposed,null),/R18_ATTESTED_POLICY_REQUIRED/);
const oldPin=/trustSha256=([a-f0-9]{64})/.exec(old.body)[1];
assert.throws(()=>request.openRequests(proposed,oldPin),/R18_POLICY_PIN/);
const proposedPath=path.join(__dirname,'policy-candidata.json');
if(!fs.existsSync(proposedPath)) fs.writeFileSync(proposedPath,proposed,{flag:'wx'});
assert.deepEqual(fs.readFileSync(proposedPath),proposed);

const fixturePath=path.join(repo,'collauda.cjs');
const source=fs.readFileSync(fixturePath);
assert.equal(request.sha(source),'bc264a56ce3631b76ba1a21228e50ecb5fbd67b51c9dfa30c481375653505c26');
assert.equal(request.sha(fs.readFileSync(path.join(repo,'common_review.cjs'))),
    'e0c4e39e839a9bc3951f1a77d451304463b272b9a916a7dcf65b9d16a655f8f6');
assert.equal(request.sha(fs.readFileSync(path.join(repo,'protected_entry.cjs'))),
    'f55d58c1b882bf02a915113253f92b9108808218f9a7162c0d1972e99509a0ac');
const text=source.toString('utf8');
const anchor='const checks=[];';
assert.equal(text.split(anchor).length,2);
const compileFixture=vm.runInThisContext('(function(require){'+text.slice(0,text.indexOf(anchor))+
    'return {rawPolicy,policyPin,arb,rq,foreign,subjects,assemble,input,signedArbRaw,prepareCommonCandidate};})');
const fixture=compileFixture(require('node:module').createRequire(fixturePath));
const fixtureRequest=request.openRequests(fixture.rawPolicy,fixture.policyPin);
assert.deepEqual(fixtureRequest.arbRequest(),request.encode(JSON.parse(fixture.signedArbRaw).body));
const ephemeralArbBody=JSON.parse(fixtureRequest.arbRequest());
function ephemeralSign(body,key){
    return request.encode({body,signature:crypto.sign(null,request.encode(body),key.privateKey).toString('base64')});
}
const oldScope=ephemeralSign({...ephemeralArbBody,scope:'BKL046_MARS_V12'},fixture.arb);
assert.throws(()=>fixtureRequest.rqRequest(oldScope),/R18_ARB_RECEIPT_SCOPE/);
assert.throws(()=>fixtureRequest.rqRequest(ephemeralSign(ephemeralArbBody,fixture.foreign)),/R18_ARB_SIGNATURE/);
assert.throws(()=>fixtureRequest.rqRequest(Buffer.from('{}')),/R18_PACKET_FIELDS/);
const rqBody=JSON.parse(fixtureRequest.rqRequest(fixture.signedArbRaw));
assert.equal(rqBody.signedArbSha256,request.sha(fixture.signedArbRaw));
const fixtureInput={...fixture.subjects,signedArbRaw:fixture.signedArbRaw,signedRqRaw:ephemeralSign(rqBody,fixture.rq)};
const released=fixture.assemble(fixtureInput);
assert.equal(released.subjectSha256,request.SUBJECT);
assert.throws(()=>fixture.prepareCommonCandidate(proposed,fixtureInput),/TRUST_ANCHOR_REQUIRED/);
const result={schema:'BKL046_R18_R2_PUBLIC_TRUST_CANDIDATE_V1',scope:request.SCOPE,
    subjectSha256:request.SUBJECT,manifestSha256:request.MANIFEST,
    previousAttestation:{url:old.html_url,scope:'BKL046_MARS_V12',policySha256:oldPin,
        matchesArbAndRqPublicKeyFingerprints:true,appliesToNewScope:false},
    candidatePolicySha256:proposedPin,fingerprints,technical:request.TECHNICAL,
    checks:{fixtureRoundTrip:true,rqRequiresValidExactArb:true,oldScopeRejected:true,foreignSignerRejected:true,
        unsignedOrMissingAttestationRejected:true,previousPolicyPinRejected:true,protectedEntryStillClosed:true},
    productionPolicyAttested:false,productionReceiptsIssued:false,servicesStarted:false,
    canonicalRegistryAccessed:false,nativeAdmissionRequested:false};
console.log(JSON.stringify(result,null,2));