'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const cp=require('node:child_process');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const operation='05664aa9514d4debb235d72284e00693';
const authorityPin='854434619113780fedf52d38c7b8ecedc92ef876e5376ca827d6365282936e4e';
const pythonPin='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const python='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe';
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');

function read(file,max,pin) {
    const info=fs.lstatSync(file);
    assert(info.isFile()&&info.nlink===1&&info.size>0&&info.size<=max,'F06_MANDATE_INPUT_TYPE');
    const raw=fs.readFileSync(file);
    assert(raw.length===info.size&&(!pin||sha(raw)===pin),'F06_MANDATE_INPUT_PIN');
    return raw;
}

function verify({stage,subjectSha256,trustSha256,arb,rq,owner,plan,approval}) {
    assert([subjectSha256,trustSha256].every(pin=>typeof pin==='string'&&/^[a-f0-9]{64}$/.test(pin)),'F06_MANDATE_EXTERNAL_PINS');
    const authority=path.join(stage,'launcher','authority.cjs');
    const code=read(authority,65536,authorityPin);
    const module={exports:{}};
    vm.compileFunction(code.toString('utf8'),['require','module'],{filename:authority})(id=>{
        assert.equal(id,'node:crypto'); return crypto;
    },module);
    const {makeAuthorityVerifier,readTrust,signed,key}=module.exports;
    const trustRaw=read(path.join(stage,'TRUST.json'),65536,trustSha256);
    const arbRaw=read(arb,65536),rqRaw=read(rq,65536),ownerRaw=read(owner,65536);
    const planSha256=sha(read(plan,1048576)),approvalSha256=sha(read(approval,1048576));
    const readLiveReservation=()=>{throw Error('F06_MANDATE_UNEXPECTED_REGISTRY_ACCESS');};
    const result=makeAuthorityVerifier({trustRaw,trustSha256,arbRaw,rqRaw,ownerRaw,
        subjectSha256,operation,planSha256,approvalSha256,readLiveReservation});
    assert.equal(typeof result,'function','F06_MANDATE_VERIFIER');
    // Constructing the verifier checks the signatures and scope. Invoking its
    // returned state machine belongs to the reviewed launcher alone.
    const trust=readTrust(trustRaw,trustSha256);
    const grant=signed(ownerRaw,key(trust.ownerPublic));
    const ensureWindow=()=>{
        const now=Date.now();
        assert(now>=grant.notBeforeMs&&now+240000<=grant.expiresAtMs,'F06_MANDATE_BUDGET_WINDOW');
    };
    ensureWindow();
    const check=path.join(__dirname,'verifica.py');
    read(check,65536,'2ddd260dcf865e1cd7c0442320b8e5c9a3da186792c1d8c438adecd051c7e9f3');
    read(python,16777216,pythonPin);
    const record=(file,raw)=>({path:path.resolve(file),sha256:sha(raw),byteLength:raw.length});
    const request={subjectSha256,planSha256,approvalSha256,reviews:{ARB:record(arb,arbRaw),RQ:record(rq,rqRaw)}};
    const compiled=JSON.parse(cp.execFileSync(python,['-I','-S','-B',check,stage,
        path.resolve(__dirname,'../BKL051-F06-Piano-per-Mandato-20261209/prepara.py'),plan,approval],
    {input:JSON.stringify(request),timeout:20000,encoding:'utf8'}));
    assert.deepEqual([compiled.scopeState,compiled.budgetSeconds,compiled.nativeStartAuthorized],
        ['RECORDS_CONSISTENT_NOT_AUTHENTICATED',240,false]);
    ensureWindow();
    return {protocol:'DSG_BKL051_F06_MANDATE_PREFLIGHT_V1',operation,subjectSha256,trustSha256,
        planSha256,approvalSha256,ownerSha256:sha(ownerRaw),arbSha256:sha(arbRaw),rqSha256:sha(rqRaw),
        expiresAtMs:grant.expiresAtMs,signatureAndScopeVerified:true,compiled,admissionRequested:false,pixInsightStarted:false};
}

function main() {
    const [stage,subjectSha256,trustSha256,arb,rq,owner,plan,approval,...extra]=process.argv.slice(2);
    assert([stage,arb,rq,owner,plan,approval].every(Boolean)&&extra.length===0,'F06_MANDATE_ARGUMENTS');
    const resolved=path.resolve(stage);
    assert(path.basename(resolved)==='pacchetto' && path.dirname(path.dirname(resolved))===path.resolve('O:/BKL051-F06-Pacchetti-Candidati'),
        'F06_MANDATE_PRODUCTION_STAGE');
    const marker=JSON.parse(read(path.join(path.dirname(resolved),'STAGED-FOR-REVIEW.json'),65536));
    assert(marker.protocol==='DSG_BKL051_F06_STAGED_FOR_REVIEW_V1'&&marker.fixtureOnly===false&&
        marker.report.f06===subjectSha256&&marker.report.trust===trustSha256&&
        Date.now()<marker.attestationReceipt.expiresAtMs,'F06_MANDATE_STAGE_RECEIPT');
    console.log(JSON.stringify(verify({stage:resolved,subjectSha256,trustSha256,arb,rq,owner,plan,approval})));
}

module.exports={verifyFixture:input=>{
    assert(/^C:\\/i.test(path.resolve(input.stage)),'F06_MANDATE_FIXTURE_STAGE');
    return verify(input);
}};
if(require.main===module) {
    try {main();} catch (error) {console.error(error.message);process.exitCode=1;}
}
