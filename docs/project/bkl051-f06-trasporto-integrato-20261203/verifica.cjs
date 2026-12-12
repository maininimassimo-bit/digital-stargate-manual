'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {spawn,execFileSync}=require('node:child_process');
const {once}=require('node:events');
const {finished}=require('node:stream/promises');
const [python,prep,integrator,base,launcher,freezer,patches,root,handoffPath]=process.argv.slice(2);
const sha=data=>crypto.createHash('sha256').update(data).digest('hex');
function pack(value) {
    if(Array.isArray(value))return '['+value.map(pack).join(',')+']';
    if(value&&typeof value==='object')return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+pack(value[key])).join(',')+'}';
    return JSON.stringify(value);
}
const bytes=value=>Buffer.from(pack(value),'ascii');
const handoffBytes=fs.readFileSync(handoffPath);
assert.equal(sha(handoffBytes),'015088997c644077b0274b7df15fd3bfef2d0a6a2b041db7a965a2357fe36ed4');
const {sendAuthorityToOriginal}=require(handoffPath);
const bank=[0,1,2,3].map(()=>crypto.generateKeyPairSync('ed25519'));
const pub=i=>bank[i].publicKey.export({format:'der',type:'spki'}).toString('base64');
const sign=(body,i)=>bytes({body,signature:crypto.sign(null,bytes(body),bank[i].privateKey).toString('base64')});
const trust=bytes({protocol:'DSG_BKL051_F06_TRUST_V2',arbPublic:pub(0),rqPublic:pub(1),ownerPublic:pub(2),supervisorPublic:pub(3)});
const trustPath=path.join(root,'TEST-ONLY-ephemeral-public.json');
fs.writeFileSync(trustPath,trust,{flag:'wx'});
execFileSync(python,['-I','-S','-B',prep,root,integrator,base,launcher,freezer,patches,process.execPath,trustPath],
    {windowsHide:true,timeout:30000,maxBuffer:16384});
const spec=JSON.parse(fs.readFileSync(path.join(root,'fixture-invocation.json')));
assert.equal(spec.moduleCount,125);
const state=path.join(root,'synthetic-state');
const production='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json';
const previousState=sha(fs.readFileSync(production));
const verifier=fs.readFileSync(path.join(root,'candidate','launcher','authority.cjs'));
const operation='3711a439a3db4040b7eb7cfcf1cd19e0';
assert.equal(operation,'3711a439a3db4040b7eb7cfcf1cd19e0');
const scope='DSG_BKL051_F06_COMPLETE_VM_LAUNCHER';
const review={protocol:'DSG_BKL051_F06_REVIEW_V1',scope,operation,subjectSha256:spec.subjectSha256,decision:'APPROVED'};
const arb=sign({...review,role:'ARB'},0);
const rq=sign({...review,role:'RQ',arbSha256:sha(arb)},1);
const planPath=path.join(root,'TEST-ONLY-plan.json');
const approvalPath=path.join(root,'TEST-ONLY-approval.json');
fs.writeFileSync(planPath,'{}',{flag:'wx'});
fs.writeFileSync(approvalPath,'{}',{flag:'wx'});
const planSha256=sha('independent non-existent plan bytes by design');
const approvalSha256=sha('{}');
const protocol='DSG_NATIVE_DARK_DRIVER_V1';
const prepPath=value=>value.replaceAll('\\','/');
const request={protocol,command:'PREPARE',planPath:prepPath(planPath),planSha256,
    approvalPath:prepPath(approvalPath),approvalSha256,budgetSeconds:3600};
const control=spawn(python,['-I','-S','-B','-c','import sys; sys.stdin.buffer.read()'],
    {windowsHide:true,stdio:['pipe','ignore','pipe']});
control.stderr.resume();
const controlExit=once(control,'close');

async function trial(name) {
    const child=spawn(spec.python,spec.argv,{windowsHide:true,stdio:['pipe','pipe','pipe','pipe','pipe']});
    const closed=once(child,'close');
    let frame='',result='',errors='';
    const deadline=setTimeout(()=>{if(child.exitCode===null&&child.signalCode===null)child.kill();},45_000);
    child.stdio[3].on('data',v=>{frame+=v.toString();});
    child.stdout.on('data',v=>{result+=v.toString();});
    child.stderr.on('data',v=>{errors+=v.toString();});
    try {
        await finished(child.stdio[3]);
        const identity=/^([0-9]+) ([0-9]+)\r?\n$/.exec(frame);
        assert(identity&&Number(identity[1])===child.pid,errors);
        const reservation=crypto.randomUUID();
        const active=bytes({protocol:'DSG_PI_SERIAL_V1',milestone:'BKL-051',operation,reservation,
            startedUTC:'2026-12-03T00:00:00Z',coordinatorPid:control.pid});
        const original=Buffer.from('{"pid":'+child.pid+',"creationFiletime":'+identity[2]+',"callerPid":'+process.pid+'}');
        fs.writeFileSync(path.join(state,'active.json'),active);
        fs.writeFileSync(path.join(state,reservation+'-acquired.json'),active,{flag:'wx'});
        fs.writeFileSync(path.join(state,reservation+'-original.json'),original,{flag:'wx'});
        const owner=sign({protocol:'DSG_BKL051_F06_OWNER_GRANT_V1',scope,operation,
            subjectSha256:spec.subjectSha256,arbSha256:sha(arb),rqSha256:sha(rq),
            planSha256:name==='wrongGrantPlan'?sha('other grant plan'):planSha256,approvalSha256,maxStarts:1,
            actions:['ACQUIRE','PREPARE','START','CLOSE_NATURAL','RELEASE'],
            notBeforeMs:Date.now()-1_000,expiresAtMs:Date.now()+180_000},2);
        await sendAuthorityToOriginal({child,identity:{status:'ORIGINAL_BOUND',pid:child.pid,callerPid:process.pid}},
            {operation,reservation,guardianPid:control.pid,activeSha256:sha(active),originalSha256:sha(original)},
            {trust,arb,rq:name==='wrongRqChain'
                ?sign({...review,role:'RQ',arbSha256:sha('unrelated ARB')},1):rq,owner,verifier});
        const commands=[{protocol,command:'STATUS'},...(name==='idleExit'?[]:[request]),{protocol,command:'EXIT'}];
        assert(commands.every(record=>['STATUS','PREPARE','EXIT'].includes(record.command)));
        child.stdin.end(commands.map(JSON.stringify).join('\n')+'\n');
        const [code,signal]=await closed;
        const rows=result.trim().split('\n').filter(Boolean).map(JSON.parse);
        assert.equal(signal,null,errors);
        assert.equal(rows[0]?.status?.prepareAttemptConsumed,false,errors+'\n'+result);
        assert.equal(rows[0]?.status?.preparation,null);
        assert.deepEqual(fs.readdirSync(path.join(root,'candidate','output')),[]);
        assert.deepEqual(fs.readdirSync(path.join(root,'candidate','ledger')),[]);
        if(name==='idleExit') {
            assert.equal(code,0,errors+'\n'+result);
            assert.equal(rows[1]?.status?.driverExitCommitted,true,errors+'\n'+result);
            return {commands:commands.map(x=>x.command),driverExitCommitted:true,parentExitCode:code};
        }
        const reason=rows.find(row=>!row.ok)?.status?.lastFailure?.message;
        const wanted=name==='correctGrantWithAlteredPlan'?'BOOTSTRAP_PIN_MISMATCH':'F06_PARENT_SIGNATURES_OR_SCOPE';
        assert.equal(reason,wanted,errors+'\n'+result);
        assert.equal(code,1,errors+'\n'+result);
        assert(rows.every(row=>row.status.preparation===null&&row.status.supervisor===null),result);
        return {commands:commands.map(x=>x.command),rejectedReason:reason,parentExitCode:code,
            stagingCreated:false,driverExitCommitted:rows.at(-1)?.status?.driverExitCommitted===true};
    } finally {
        clearTimeout(deadline);
        if(!child.stdio[4].writableEnded)child.stdio[4].end();
        if(!child.stdin.writableEnded)child.stdin.end();
    }
}

async function main(){
    const results={};
    try {
        for(const name of ['idleExit','wrongGrantPlan','wrongRqChain','correctGrantWithAlteredPlan'])
            results[name]=await trial(name);
        assert.equal(sha(fs.readFileSync(production)),previousState);
        const report={results,integratedModules:spec.moduleCount,fixtureSubjectSha256:spec.subjectSha256,
            ephemeralTrust:true,isolatedObserver:true,canonicalRegistryUnchanged:true,
            scientificInputsRead:false,admissionRequested:false,pixInsightStarted:false};
        fs.writeFileSync(path.join(root,'riscontro.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
        console.log(JSON.stringify(report));
    } finally {
        control.stdin.end();
        await controlExit;
    }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
