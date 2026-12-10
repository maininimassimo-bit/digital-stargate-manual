'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const {bindRegister,stable}=require('./registro.cjs');
const {handle}=require('./emissione.cjs');
const hash=raw=>createHash('sha256').update(raw).digest('hex');
const subjects={science:'a'.repeat(64),composition:'b'.repeat(64),release:'c'.repeat(64)};
const role='arb',operation='review',requestSha256='d'.repeat(64);
const clock=()=>1796880000000;
const root=fs.mkdtempSync('O:/decam-role-register-');
const approval=path.join(root,'authority.json');
const initial=Buffer.from(JSON.stringify({schema:'BKL046_DECAM_RECEIPT_AUTHORIZATION_R5_V1',role,operation,
    requestSha256,subjects,evidenceSha256:'e'.repeat(64),notBeforeMs:clock()-2000,expiresAtMs:clock()+60000}));
const body=Buffer.from('fixture-protected-body');
const job={role,identifier:'science-review',bodySha256:hash(body),subjects};
try{
    fs.writeFileSync(approval,initial,{flag:'wx'});
    const config={root:path.normalize(root),role,operation,requestSha256,review:initial,readReview:()=>stable(approval),clock};
    const one=bindRegister(config);
    assert(one.guard(job));
    assert.equal(one.authorizedAndConsumed(job,body),false);
    assert.throws(()=>one.consume({...job,role:'rq'}),/DECAM_RECEIPT_REGISTER_UNAUTHORIZED/);
    assert.throws(()=>one.consume({...job,subjects:{...subjects,release:'f'.repeat(64)}}),/DECAM_RECEIPT_REGISTER_UNAUTHORIZED/);
    assert(one.consume(job));
    assert(one.authorizedAndConsumed(job,body));
    assert.equal(one.authorizedAndConsumed(job,Buffer.from('wrong body')),false);
    const reopened=bindRegister(config);
    assert.equal(reopened.authorizedAndConsumed(job,body),false);
    assert.equal(reopened.consume(job),false);
    assert.throws(()=>bindRegister({...config,clock:()=>clock()+61000}),/DECAM_RECEIPT_REGISTER_DRIFT/);
    assert.throws(()=>handle({role:'operator',operation:'review',inputs:{}},null,null),/DECAM_RECEIPT_WORKER_OPERATION/);
    fs.writeFileSync(approval,Buffer.from('{}'));
    assert.throws(()=>one.authorizedAndConsumed(job,body),/DECAM_RECEIPT_REGISTER_DRIFT/);
}finally{
    for(const entry of fs.readdirSync(root))fs.unlinkSync(path.join(root,entry));
    fs.rmdirSync(root);
}
console.log(JSON.stringify({actualNtfsExclusiveConsumption:true,replayRefusedAfterNewRegisterInstance:true,
    unauthorizedRoleAndBodyRefused:true,expiredOrAlteredAuthorizationRefused:true,
    receiptWorkerUnexpectedOperationRefused:true,serviceStarted:false,commissionedKeysOpened:false},null,2));
