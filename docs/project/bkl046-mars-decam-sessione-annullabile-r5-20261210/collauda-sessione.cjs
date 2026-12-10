'use strict';

const assert=require('node:assert/strict');
const {bindRun,nativeParent}=require('./sessione-annullabile.cjs');
const SID='S-1-5-21-1-2-3-43127';
const launcher={pid:process.pid,session:1,imageSha256:'c'.repeat(64),creationFiletime:'1234'};

function fixture(runNative,overrides={}){
    const calls={deployment:0,operator:0,close:0,spawn:0};
    const run=bindRun({controller:'fixture',readAuthority:()=>({
        subjectSha256:'a'.repeat(64),enrollment:{sessionNonce:'1'.repeat(32)},recheckComposition:()=>true,
    }),observeIdentity:()=>({launcher,userSid:SID}),policy:()=> 'b'.repeat(64),
    startBridge:async()=>{
        return {facts:{pid:launcher.pid+2},bind:async()=>{},
            async startDeployment(input){calls.deployment++;return overrides.deployment?.(input);},
            async startOperator(){calls.operator++;},
            async close(){calls.close++;}};
    },startController:async()=>({pid:launcher.pid+3,session:1}),runNative});
    return {calls,run:signal=>run({chain:{},spawnParent(){calls.spawn++;},attachWire(){}},{operatorSid:SID,signal})};
}

async function main(){
    const stop=new AbortController();
    const afterBind=fixture(async(options,actions)=>{
        assert.deepEqual(actions.parent,nativeParent(launcher));
        assert.equal(actions.signal,stop.signal);
        stop.abort();
        assert.throws(()=>options.spawnParent(),/DECAM_ADMIN_SESSION_CANCELLED/);
        await assert.rejects(actions.startDeployment({}),/DECAM_ADMIN_SESSION_CANCELLED/);
        await assert.rejects(actions.startOperator({}),/DECAM_ADMIN_SESSION_CANCELLED/);
        return 'phantom success';
    });
    await assert.rejects(afterBind.run(stop.signal),/DECAM_ADMIN_SESSION_CANCELLED/);
    assert.deepEqual(afterBind.calls,{deployment:0,operator:0,close:1,spawn:0});

    for(const source of ['outer','inner']){
        const outer=new AbortController(),inner=new AbortController();
        const pending=fixture(async(_options,actions)=>{
            await actions.startDeployment({signal:inner.signal});
            await actions.startOperator({});
        },{deployment({signal}){
            assert(!signal.aborted);
            (source==='outer'?outer:inner).abort();
            assert(signal.aborted);
            return {late:true};
        }});
        await assert.rejects(pending.run(outer.signal),/DECAM_ADMIN_SESSION_CANCELLED/);
        assert.deepEqual(pending.calls,{deployment:1,operator:0,close:1,spawn:0});
    }

    const valid=fixture(async(options,actions)=>{
        options.spawnParent();
        await actions.startDeployment({});
        await actions.startOperator({});
        return 'fixture completed';
    });
    assert.equal(await valid.run(),'fixture completed');
    assert.deepEqual(valid.calls,{deployment:1,operator:1,close:1,spawn:1});
    console.log(JSON.stringify({postBindAbortFencedBothActions:true,abortPreventsNativeParentSpawn:true,
        suppressedCancellationCannotReturnSuccess:true,bothAbortSignalsPropagated:true,lateReceiptDiscarded:true,
        secondOperationSkippedAfterAbort:true,bridgeCleanupOnce:true,ordinarySuccessPathPreserved:true},null,2));
}

main().catch(error=>{console.error(error);process.exitCode=1;});
