'use strict';

const assert=require('node:assert/strict');
const {randomUUID,createHash}=require('node:crypto');
const {setTimeout:wait}=require('node:timers/promises');
const {compose,imagePathSha256}=require('./avvio-scm.cjs');
const {makeController}=require('./canale.cjs');
const hash=raw=>createHash('sha256').update(raw).digest('hex');
const operation='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const protocol='DSG_DECAM_ORION_PARENT_AUTHORITY_V1';
const job='a'.repeat(64),dispatcher='b'.repeat(64),descriptor='c'.repeat(64);
const profile={slot:221};
const canonical=row=>Array.isArray(row)?'['+row.map(canonical).join(',')+']':row&&typeof row==='object'?
    '{'+Object.keys(row).sort().map(key=>JSON.stringify(key)+':'+canonical(row[key])).join(',')+'}':JSON.stringify(row);

function caseFor({latency,preparationTimeoutMs,signerDeadlineMs=100}){
    const events=[];
    const scope={operation,reservation:randomUUID(),session:2,originalParentPid:2345,descriptorSha256:descriptor};
    const grant={activeSha256:'d'.repeat(64),originalSha256:'e'.repeat(64),currentSha256:'f'.repeat(64),
        r4ManifestSha256:'0'.repeat(64)};
    const raw=Buffer.from('fixture-handoff');
    const handoffSha256=hash(raw);
    const transport={bridge:{fixture:true},
        async bindServer(){events.push('operator bound');return {fixture:true};},
        async close(){events.push('transport closed');}};
    const observer={identity:{fixture:true},
        async bindService(){events.push('observer bound');},
        async close(){events.push('observer closed');}};
    const candidate={dispatcherSha256:dispatcher,prepare:()=>({raw,sha256:handoffSha256}),
        transport:{async parkTransport(){events.push('transport parked');return transport;},
            bindSessionSigner(){return ()=>async()=>{events.push('signed');return 'fixture-permit';};}}};
    const subject={chain:{},parent:{},bound:{grant},access:{},acknowledgement:{},usage:{},scope,claim:{sessionNonce:'1'.repeat(32)},
        readLease:()=>({...scope,...grant}),live:()=>true,operatorSid:'S-1-5-21-1-2-3-4',
        parkObserver:async()=>observer,
        async dispatch({signal}){
            events.push('dispatch entered');
            await wait(latency);
            events.push(signal.aborted?'late response cancelled':'dispatch confirmed');
            return {handoffSha256,dispatcherSha256:dispatcher,pid:10101,jobSha256:job,
                scmImagePathSha256:imagePathSha256(job,handoffSha256)};
        }, preparationTimeoutMs};
    const scm=compose(candidate,subject);
    const answer=makeController({scope,guard:()=>true,authority:{
        start(_body,permit){assert.equal(permit,'fixture-permit');return true;}},
        issueStartPacket:scm.issue,issueClosePacket:scm.issue,reviewedUi:profile,descriptorSha256:descriptor,
        recordOutcome:()=>{throw Error('Unexpected outcome');},signerDeadlineMs,prepareReview:scm.ready});
    const message=(sequence,verb,body)=>Buffer.from(canonical({protocol,sequence,verb,body,reservation:scope.reservation}));
    const review=message(1,'REVIEW',{descriptorSha256:descriptor,profile});
    const start=message(2,'ISSUE_START',{reservation:scope.reservation,action:'START_NATIVE'});
    scm.prepare();
    return {answer,review,start,events,scm};
}

async function main(){
    const slow=caseFor({latency:31_500,preparationTimeoutMs:40_000});
    const startTime=performance.now();
    const waiting=slow.answer(slow.review);
    const afterReview=await waiting;
    assert.equal(afterReview.result,true);
    assert(performance.now()-startTime>30_000);
    assert.deepEqual(slow.events.slice(-3),['dispatch confirmed','operator bound','observer bound']);
    assert.equal((await slow.answer(slow.start)).result,true);
    assert.equal(slow.events.at(-1),'signed');
    await slow.scm.close();

    const expires=caseFor({latency:100,preparationTimeoutMs:25});
    const stopped=await expires.answer(expires.review);
    assert.equal(stopped.error,'DECAM_CHANNEL_SCM_PREPARATION_DEADLINE');
    await assert.rejects(expires.answer(expires.start),/DECAM_CHANNEL_FENCED/);
    await wait(140);
    assert(expires.events.includes('late response cancelled'));
    assert(!expires.events.includes('operator bound')&&!expires.events.includes('signed'));
    for(const action of ['transport closed','observer closed'])assert.equal(expires.events.filter(x=>x===action).length,1);
    console.log(JSON.stringify({actualWaitOver30Seconds:true,permitClockStartsAfterPreparedReview:true,
        expiresBeforePermit:true,lateDispatchCannotBindOrSign:true,exactlyOnceCleanup:true,
        scmDispatchSimulated:true,canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});