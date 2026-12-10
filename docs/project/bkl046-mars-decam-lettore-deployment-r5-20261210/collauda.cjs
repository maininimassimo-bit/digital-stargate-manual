'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const {createHash}=require('node:crypto');
const path=require('node:path');
const vm=require('node:vm');
const {createRequire}=require('node:module');
const {bindReadback,installedReader}=require('./firmatario.cjs');
const source=path.resolve(__dirname,'../BKL046-MARS-DECam-Mandato-SCM-R5-20261210/collauda-mandato.cjs');
const original=fs.readFileSync(source);
assert.equal(createHash('sha256').update(original).digest('hex'),
    '0038e42ae92f51e298ad1e12a483032e9a3483433e4c8e68451cf993d609cd8b');
let code=original.toString('utf8').replace(/\r\n/g,'\n');

function replace(from,to) {
    assert.equal(code.split(from).length,2);
    code=code.replace(from,to);
}

replace('    const settings={chain:inputs,verifyChain,observeTrust:()=>trustObservation,', `
    const claim={operation:lease.operation,sessionNonce,enrollmentSha256:hash(inputs.enrollmentRaw),
        operatorGrantSha256:hash(inputs.ownerRaw),subjectSha256:inputs.subjectSha256};
    let identity=['1','18446744073709551615','3','4','5'];
    const reader=()=>bindReadback({claim,handoff,sample(request){
        assert(Buffer.from(request.handoff,'base64').equals(handoff));
        assert.deepEqual(request.claim,claim);
        return {lease:{...lease},acquisition:{...acquired},acquisitionIdentity:identity};
    }});
    const bound=reader();
    assert.throws(()=>installedReader({python:path.normalize('C:/Program Files/DSG-MARS-v12-Signer/python/python.exe'),
        claim,handoff,servicePid:123,imagePathSha256:'a'.repeat(64)}),/DECAM_DEPLOYMENT_GUARD_TOKEN/);
    const attemptRead=reader();
    identity=['1','18446744073709551614','3','4','5'];
    assert.throws(attemptRead.acquisition,/DECAM_DEPLOYMENT_READER_DRIFT/);
    identity=['1','18446744073709551615','3','4','5'];
    assert.throws(attemptRead.lease,/DECAM_DEPLOYMENT_READER_FENCED/);
    const settings={chain:inputs,verifyChain,observeTrust:()=>trustObservation,`);
replace('        readLease:()=>({...lease}),readAcquisition:()=>acquired,trustedPin:inputs.trustSha256,',
    '        readLease:bound.lease,readAcquisition:bound.acquisition,trustedPin:inputs.trustSha256,');
replace('    console.log(JSON.stringify({ actualArbRqEnrollmentAndOwnerSignatures: true, ephemeralKeys: true,',
    '    console.log(JSON.stringify({ actualArbRqEnrollmentAndOwnerSignatures: true, ephemeralKeys: true,'+
    ' productionReadbackAdapterUsed: true, ordinaryReadbackAborted: true, acquisitionIdentityDriftFenced: true,');
replace('} finally {\n    fs.rmdirSync(work);\n}', '} finally {\n    if(fs.readdirSync(work).length===0) fs.rmdirSync(work);\n}');
vm.runInThisContext('(function(require,__dirname,bindReadback,installedReader){'+code+'\n})',
    {filename:source})(createRequire(source),path.dirname(source),bindReadback,installedReader);