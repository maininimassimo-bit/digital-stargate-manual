'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const [root]=process.argv.slice(2);
const roles=['arb','rq','deployment','operator','observer'];
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
function bytes(value){return Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(value).sort())));}

const keys={};
for(const role of roles){
    const raw=fs.readFileSync(path.join(root,'public',role,'key.json'));
    const record=JSON.parse(raw);
    assert(raw.equals(bytes(record)));
    const {proof,...body}=record;
    assert.equal(body.role,role);
    assert.equal(body.operation,'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001');
    assert.equal(body.schema,'BKL046_DECAM_V4_ROLE_IDENTITY_V1');
    assert.equal(body.host,'DSG-SHARED');
    assert(Number.isFinite(Date.parse(body.commissionedAtUtc)));
    const der=Buffer.from(body.spki,'base64');
    assert.equal(hash(der),body.spkiSha256);
    const key=crypto.createPublicKey({type:'spki',format:'der',key:der});
    assert.equal(key.asymmetricKeyType,'ed25519');
    assert(crypto.verify(null,bytes(body),key,Buffer.from(proof,'base64')));
    keys[role]={spki:body.spki,sha256:body.spkiSha256};
}
assert.equal(new Set(Object.values(keys).map(value=>value.sha256)).size,roles.length);
const trust=bytes({schema:'DECAM_ORION_ROLE_TRUST_V2',
    ...Object.fromEntries(roles.map(role=>[role,keys[role].spki]))});
console.log(JSON.stringify({schema:'BKL046_DECAM_V4_TRUST_DRAFT_V1',host:'DSG-SHARED',
    operation:'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',selfProofsVerified:roles.length,
    trustSha256:hash(trust),trust:JSON.parse(trust),fingerprints:Object.fromEntries(roles.map(role=>[role,keys[role].sha256])),
    productionAttested:false,admissionRequested:false},null,2));
