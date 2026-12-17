'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {stageFixture}=require('./congela.cjs');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const base=path.join(__dirname,'collaudo-locale');
const trust=fs.readFileSync(path.resolve(__dirname,'../BKL051-F06-Ricongelamento-Replica-Fisica-20261209/trust-fixture.json'));
const attestation=Buffer.from('fixture locale per verificare la consegna dei byte');
const handoff={protocol:'DSG_BKL051_F06_FREEZE_INPUT_V1',receipt:{status:'VERIFIED_INPUT_FOR_NEW_FREEZE',
    verificationOnly:true, reviewOrGrantIssued:false, admissionRequested:false, gateWritten:false,
    operationRef:'05664aa9514d4debb235d72284e00693', trustSha256:sha(trust), attestationSha256:sha(attestation),
    expiresAtMs:Date.now()+60000}, publicInputs:{attestationBase64:attestation.toString('base64'),trustBase64:trust.toString('base64')}};

function reject(name, value, reason) {
    const target=path.join(base,name);
    assert(!fs.existsSync(target));
    assert.throws(()=>stageFixture(value,target),reason);
    assert(!fs.existsSync(target));
}
reject('expired',{...handoff,receipt:{...handoff.receipt,expiresAtMs:0}},/F06_STAGE_RECEIPT/);
reject('wrong-operation',{...handoff,receipt:{...handoff.receipt,operationRef:'0'.repeat(32)}},/F06_STAGE_RECEIPT/);
reject('wrong-trust',{...handoff,publicInputs:{...handoff.publicInputs,trustBase64:'e30='}},/F06_STAGE_INPUT_HASH/);
reject('wrong-attestation',{...handoff,publicInputs:{...handoff.publicInputs,attestationBase64:'e30='}},/F06_STAGE_INPUT_HASH/);
const result=stageFixture(handoff,base);
assert.equal(result.fixtureOnly,true);
assert.equal(result.report.filesVerified,148);
assert.equal(result.report.f06,result.report.pythonSubject);
assert.equal(result.report.f06,result.node.nodeSubject);
assert.equal(result.report.productionApproved,false);
assert.equal(result.node.verifiedLauncherMembers,23);
assert.deepEqual(fs.readFileSync(path.join(result.target,'TRUST.json')),trust);
assert.deepEqual(fs.readFileSync(path.join(result.target,'..','attestation.json')),attestation);
assert.equal(sha(fs.readFileSync(path.join(result.target,'COMMON-SUBJECT.review.json'))),result.report.common);
assert.deepEqual(JSON.parse(fs.readFileSync(path.join(result.target,'..','STAGED-FOR-REVIEW.json'))),result);
console.log(JSON.stringify({pythonNodeSubject:result.report.f06, commonSubject:result.report.common,
    sourceFilesVerified:148, invalidHandoffsBeforeWrite:4, exactPublicInputs:true, receiptWrittenLast:true,
    syntheticInputs:true, productionApproved:false, admissionRequested:false, pixInsightStarted:false}));
