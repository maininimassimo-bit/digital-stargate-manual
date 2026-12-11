'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const cp=require('node:child_process');

const operation='05664aa9514d4debb235d72284e00693';
const scope='DSG_BKL051_F06_COMPLETE_VM_LAUNCHER';
const authorityPin='854434619113780fedf52d38c7b8ecedc92ef876e5376ca827d6365282936e4e';
const builderPin='583a479573c40e9a68de878433465ff8f61780381aef6e743c75ad80f00f1094';
const python='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe';
const material='O:/BKL051-M51-F06-materiale-20261204/material.json';
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');

function read(file,max,pin) {
    const info=fs.lstatSync(file);
    assert(info.isFile()&&info.nlink===1&&info.size>0&&info.size<=max,'F06_PLAN_INPUT_TYPE');
    const raw=fs.readFileSync(file);
    assert(raw.length===info.size&&(!pin||sha(raw)===pin),'F06_PLAN_INPUT_PIN');
    return raw;
}

function plan({stage,subjectSha256,trustSha256,arb,rq,output}) {
    assert([subjectSha256,trustSha256].every(pin=>/^[a-f0-9]{64}$/.test(pin)),'F06_PLAN_EXTERNAL_PINS');
    const subject=JSON.parse(read(path.join(stage,'review-subject.json'),65536,subjectSha256));
    assert.equal(subject.protocol,'DSG_BKL051_F06_REVIEW_SUBJECT_V2');
    assert.equal(subject.launcherMembersSha256['authority.cjs'],authorityPin);
    const authority=path.join(stage,'launcher','authority.cjs');
    const bytes=read(authority,65536,authorityPin);
    const module={exports:{}};
    vm.compileFunction(bytes.toString('utf8'),['require','module'],{filename:authority})(id=>{
        assert.equal(id,'node:crypto'); return crypto;
    },module);
    const {readTrust,signed,key}=module.exports;
    const trust=readTrust(read(path.join(stage,'TRUST.json'),65536,trustSha256),trustSha256);
    const reviews={};
    for (const [role,file,publicKey] of [['ARB',arb,trust.arbPublic],['RQ',rq,trust.rqPublic]]) {
        const raw=read(file,65536);
        const body=signed(raw,key(publicKey));
        const expected={protocol:'DSG_BKL051_F06_REVIEW_V1',scope,role,operation,subjectSha256,decision:'APPROVED'};
        if (role==='RQ') expected.arbSha256=reviews.ARB.sha256;
        assert.deepEqual(body,expected,'F06_PLAN_REVIEW_SCOPE:'+role);
        reviews[role]={path:path.resolve(file),sha256:sha(raw),byteLength:raw.length};
    }
    const prep=path.join(__dirname,'prepara.py');
    read(prep,65536,builderPin);
    read(python,16777216,subject.bootstrapBinding.pythonExecutableSha256);
    const raw=cp.execFileSync(python,['-I','-S','-B',prep,path.resolve(stage),material],{
        input:JSON.stringify({subjectSha256,reviews}),timeout:20000,maxBuffer:1048576,
    });
    fs.writeFileSync(output,raw,{flag:'wx'});
    return {protocol:'DSG_BKL051_F06_PLAN_FOR_OWNER_V1',operation,subjectSha256,trustSha256,
        planPath:path.resolve(output),planSha256:sha(raw),arbSha256:reviews.ARB.sha256,rqSha256:reviews.RQ.sha256,
        ownerGrantIssued:false,admissionRequested:false,pixInsightStarted:false};
}

function main() {
    const [stage,subjectSha256,trustSha256,arb,rq,...extra]=process.argv.slice(2);
    assert(stage&&arb&&rq&&extra.length===0,'F06_PLAN_ARGUMENTS');
    const resolved=path.resolve(stage);
    const enclosing=path.dirname(resolved);
    assert(path.basename(resolved)==='pacchetto' && path.dirname(enclosing)===path.resolve('O:/BKL051-F06-Pacchetti-Candidati'),
        'F06_PLAN_PRODUCTION_STAGE');
    assert.deepEqual(fs.realpathSync.native(resolved).toLowerCase(),resolved.toLowerCase(),'F06_PLAN_STAGE_ALIAS');
    const receipt=JSON.parse(read(path.join(enclosing,'STAGED-FOR-REVIEW.json'),65536));
    assert(receipt.protocol==='DSG_BKL051_F06_STAGED_FOR_REVIEW_V1' && receipt.fixtureOnly===false &&
        receipt.report.f06===subjectSha256 && receipt.report.trust===trustSha256 &&
        Date.now()<receipt.attestationReceipt.expiresAtMs,'F06_PLAN_STAGE_RECEIPT');
    console.log(JSON.stringify(plan({stage:resolved,subjectSha256,trustSha256,arb,rq,
        output:path.join(enclosing,'PREPARE-plan.json')})));
}

module.exports={planFixture:input=>{
    assert([input.stage,input.output].every(file=>/^C:\\/i.test(path.resolve(file))),'F06_PLAN_FIXTURE_PATH');
    return plan(input);
}};
if(require.main===module) {
    try {main();} catch (error) {console.error(error.message);process.exitCode=1;}
}
