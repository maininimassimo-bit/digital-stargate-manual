'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {createHash}=require('node:crypto');
const {createRequire}=require('node:module');
const vm=require('node:vm');
const path=require('node:path');
const previous=path.resolve(__dirname,'../BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210/collauda-mandato.cjs');
const source=fs.readFileSync(previous);
const sha=raw=>createHash('sha256').update(raw).digest('hex');
assert.equal(sha(source),'bdbe6788432c361512f915bfa8db7816754dc719347aae994e87b54396d36198');
let code=source.toString('utf8').replace(/\r\n/g,'\n');
function replace(from,to){
    assert.equal(code.split(from).length,2);
    code=code.replace(from,to);
}
replace("require('./verifica-richiesta.cjs')","candidate");
replace("path.join(__dirname, 'dispatcher.py')","localDispatcher");
replace("    assert.equal(attempt().jobSha256, hash(Buffer.from(packet(original), 'base64')));",`
    assert.equal(attempt().jobSha256, hash(Buffer.from(packet(original), 'base64')));
    assert.equal(attempt().authorityExpiresAtMs,
        Math.min(JSON.parse(inputs.ownerRaw).body.expiresAtMs,JSON.parse(inputs.enrollmentRaw).body.expiresAtMs));
    assert.throws(()=>attempt(packet({...original,expiresAtMs:original.notBeforeMs+60001})),
        /DECAM_SCM_JOB_DISPATCH_WINDOW/);
    assert.throws(()=>attempt(packet({...original,authorityExpiresAtMs:Date.now()+3600000})),
        /DECAM_SCM_JOB_FORMAT/);`);
replace('    console.log(JSON.stringify({ actualArbRqEnrollmentAndOwnerSignatures: true, ephemeralKeys: true,',
    '    console.log(JSON.stringify({ actualArbRqEnrollmentAndOwnerSignatures: true, ephemeralKeys: true,'+
    ' actualSignedAuthorityProjected:true, oversizedSignedDispatchRejected:true, unverifiedAuthorityOverrideRejected:true,');
vm.runInThisContext('(function(require,__dirname,candidate,localDispatcher){'+code+'\n})',
    {filename:previous})(createRequire(previous),path.dirname(previous),require('./verifica-richiesta.cjs'),
        path.join(__dirname,'dispatcher.py'));