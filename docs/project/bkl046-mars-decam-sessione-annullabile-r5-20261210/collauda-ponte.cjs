'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const {randomBytes,createHash}=require('node:crypto');
const path=require('node:path');
const {spawn,spawnSync}=require('node:child_process');
const {once}=require('node:events');
const {startBridge}=require('./trasporto.cjs');
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const fixture=path.join(__dirname,'server-prova.py');
const params=['-I','-S','-B',fixture];
const sid=process.argv[2];
const hash=raw=>createHash('sha256').update(raw).digest('hex');
const handoff=Buffer.from('{"nonce":"fixture","creationFiletime":1795441506472771900}');
const request=Buffer.from(JSON.stringify({schema:'BKL046_DECAM_DEPLOYMENT_REQUEST_R5_V1',
    chain:{subjectSha256:'a'.repeat(64),fixtureMaterial:'a'.repeat(100000)},
    handoff:handoff.toString('base64'),handoffSha256:hash(handoff)}));
const deployment={request,requestSha256:hash(request),policySha256:'b'.repeat(64),imagePathSha256:'c'.repeat(64)};

function identity(pid){
    const sample=spawnSync(python,[...params,'identity',String(pid)],{encoding:'utf8',timeout:5000,windowsHide:true});
    assert.equal(sample.status,0,sample.stderr);
    return JSON.parse(sample.stdout);
}

async function fixtureRun(parent,run,expected,mode='normal',signal){
    const nonce=randomBytes(16).toString('hex');
    const transport=await startBridge({parent,nonce,fixture:true,timeoutMs:8000,signal});
    const server=spawn(python,[...params,'server',nonce,sid,mode],{windowsHide:true,stdio:['pipe','pipe','inherit']});
    const stopped=once(server,'close');
    try{
        const ready=Promise.race([once(server.stdout,'data'),stopped.then(([code])=>{
            throw Error('Fixture closed with '+code);
        })]);
        server.stdin.end(JSON.stringify(transport.facts)+'\n');
        assert.equal((await ready)[0].toString().trim(),'READY');
        await transport.bind(identity(server.pid));
        await run(transport,server);
        const [code]=await stopped;
        assert.equal(code,expected);
    }finally{
        await transport.close().catch(()=>{});
        if(server.exitCode===null&&server.signalCode===null)server.kill();
        await stopped;
    }
}

async function main(){
    const parent=identity(process.pid);
    await fixtureRun(parent,async bridge=>{
        const receipt=await bridge.startDeployment(deployment);
        assert.equal(receipt.service,'DSGDecamV4Deployment');
        const row=JSON.parse(receipt.response);
        const job=Buffer.from(row.job,'base64');
        assert.equal(hash(job),row.jobFileSha256);
        assert.equal((await bridge.startOperator({job,jobSha256:hash(job),handoff,handoffSha256:hash(handoff)})).pid,1234);
    },0);
    const external=new AbortController();
    await fixtureRun(parent,async (bridge,server)=>{
        const arrived=once(server.stdout,'data');
        const request=bridge.startDeployment(deployment);
        const refused=assert.rejects(request,/DECAM_ADMIN_NODE_CANCELLED/);
        assert.equal((await arrived)[0].toString().trim(),'REQUEST');
        const disconnected=once(server.stdout,'data');
        external.abort();
        await refused;
        assert.equal((await disconnected)[0].toString().trim(),'CLOSED');
        await assert.rejects(bridge.startOperator({}),/DECAM_ADMIN_NODE_CANCELLED/);
    },0,'abort',external.signal);
    const wrong=await startBridge({parent,nonce:randomBytes(16).toString('hex'),fixture:true});
    try{
        await assert.rejects(wrong.startOperator({}),/DECAM_ADMIN_NODE_ORDER/);
        await assert.rejects(wrong.startDeployment(deployment),/DECAM_ADMIN_NODE_ORDER/);
    }finally{await wrong.close().catch(()=>{});}
    await assert.rejects(startBridge({parent:{...parent,creationFiletime:'1'},nonce:randomBytes(16).toString('hex'),
        fixture:true}),/DECAM_ADMIN_NODE_CHILD/);
    console.log(JSON.stringify({actualNodeAndPythonProcesses:true,actualWin32NamedPipe:true,actualParentFiletimeBound:true,
        requestAndResponseOver100k:true,samePipeForBothActions:true,wrongOrderFencesBridge:true,
        externalAbortClosedBoundPipeDuringPendingDispatch:true,closedPeerPreventedFixtureScmEntry:true,
        actualScmStarted:false,serviceRepliesSimulated:true,canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
