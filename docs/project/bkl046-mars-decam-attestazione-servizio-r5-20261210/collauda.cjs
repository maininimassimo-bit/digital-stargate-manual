'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {source,check,issueWithOwnerAttestation}=require('./collega.cjs');
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const live=JSON.parse(fs.readFileSync(path.join(__dirname,'riscontro-live.json')));
const accepted={...live,status:'ATTESTED',ownerComment:{id:42,authorId:304545711,
    url:'https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659#issuecomment-42',
    createdAt:'2026-12-10T00:00:00Z',updatedAt:'2026-12-10T00:00:01Z'}};
assert.equal(check(accepted).ownerComment.id,42);
assert.throws(()=>check({...accepted,ownerComment:{...accepted.ownerComment,authorId:7}}),/OWNER_SCOPE/);
assert.throws(()=>check({...accepted,ownerComment:{...accepted.ownerComment,url:'https://github.com/'}}),/OWNER_SCOPE/);
assert.throws(()=>check({...accepted,commit:'a'.repeat(40)}),/TRUST_SCOPE/);
if(live.status==='PENDING_OWNER_ATTESTATION'){
    assert.throws(source(python),/DECAM_SERVICE_TRUST_OWNER_PENDING/);
    const input={python,observeTrust:()=>accepted};
    Object.defineProperty(input,'chain',{get(){return undefined;}});
    assert.throws(()=>issueWithOwnerAttestation(input),/DECAM_SERVICE_TRUST_OWNER_PENDING/);
}else assert.deepEqual(source(python)(),live);
console.log(JSON.stringify({actualGithubAnonymousTransport:true,liveStatus:live.status,
    callerSuppliedObservationCannotReplaceSource:true,wrongOwnerRefused:true,wrongCommentLinkRefused:true,
    wrongCommitRefused:true,canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));