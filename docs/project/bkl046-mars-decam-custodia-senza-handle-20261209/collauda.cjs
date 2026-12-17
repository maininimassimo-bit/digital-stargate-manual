'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawn,spawnSync}=require('node:child_process');
const {once}=require('node:events');
const {createInterface}=require('node:readline');
const {setTimeout:pause}=require('node:timers/promises');
const {OPERATION,inspectInstalled,loadAdapter,runBound,sha}=require('./operatore.cjs');

const python=process.argv[2];
const vendor=process.argv[3];
const adapter=inspectInstalled(python);
const entry=path.join(__dirname,'testimone.py');
const guardianEntry=path.join(__dirname,'..','BKL046-MARS-DECam-R4-Firmato-Differenziale-20261209','evidenza.py');
const canonical='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json';
const pin='7'.repeat(64);
const base=['-I','-S','-B'];
const nonce=()=>crypto.randomBytes(16).toString('hex');

async function run(mode){
    const root=fs.mkdtempSync('O:/decam-r4-firmato-fd3-');
    const state=path.join(root,'replica');
    const outputs=path.join(root,'diagnostics');
    let guard,guardDone,child,childDone,transcript,acquired;
    let starts=0,releases=0,awardCalls=0,observation;
    const reserve=loadAdapter(adapter,(file,args,options)=>{
        assert.equal(file,python);
        assert.deepEqual(args.slice(-6),['--milestone','BKL-046','--operation',OPERATION,'--guardian','--identity-v2']);
        guard=spawn(file,[...base,guardianEntry,'guardian',state],options);
        guardDone=once(guard,'close');
        const write=guard.stdin.write.bind(guard.stdin);
        guard.stdin.write=(value,...rest)=>{
            if(JSON.parse(value).command==='RELEASE')releases++;
            return write(value,...rest);
        };
        return guard;
    });
    const claim={action:'ACQUIRE',claimSha256:'2'.repeat(64),sessionNonce:nonce()};
    try {
        const result=await runBound({startOriginal:reserve,python,subjectSha256:pin,
            authorizeAcquire:()=>mode==='missingAcquire'?null:claim,
            spawnParent(){
                starts++;
                child=spawn(python,[...base,entry,mode,state,mode==='wrongSubject'?'8'.repeat(64):pin,vendor],
                            {windowsHide:true,stdio:['pipe','pipe','pipe','pipe']});
                childDone=once(child,'close');
                child.stderr.on('data',data=>process.stderr.write(data));
                return child;
            },
            collectBound(ack){
                assert.equal(ack.pid,child.pid);
                const data={ack,request:'fd3-'+nonce(),nonce:nonce(),reviewed_ui:{slot:221},
                    invocations:{original:'fd3-original',gradientOnly:'fd3-gradient',gradientAndSources:'fd3-both'}};
                const observed=spawnSync(python,[...base,entry,'collect',state],
                    {input:JSON.stringify(data),timeout:5000,maxBuffer:16384});
                assert.equal(observed.status,0,observed.stderr.toString());
                const collected=JSON.parse(observed.stdout);
                acquired=fs.readFileSync(path.join(state,'active.json'));
                assert.equal(sha(acquired),collected.grant.activeSha256);
                return collected;
            },
            attachBound(original,collected,enrollment){
                assert.equal(original,child);
                const io=createInterface({input:original.stdout,crlfDelay:Infinity});
                transcript=[];
                io.on('line',line=>{
                    const row=JSON.parse(line);
                    transcript.push(row);
                    if(row.status==='BOUND_WITNESS') original.stdin.write('{"continue":"original-pipe"}\n');
                    if(['OWNED_WITNESS','CREATION_WITNESS'].includes(row.status)){
                        original.stdin.end();
                        const noHandle=row.status==='CREATION_WITNESS';
                        observation=(async()=>{
                            const marker=path.join(outputs,'custodia-incerta.json');
                            const deadline=Date.now()+7000;
                            try {
                                while(!fs.existsSync(marker)&&Date.now()<deadline) await pause(25);
                                const held=JSON.parse(fs.readFileSync(marker));
                                assert.equal(held.observedChildPid,noHandle?null:row.pid);
                                assert.equal(held.releaseAuthorized,false);
                                assert.equal(held.originalParentPid,original.pid);
                                assert.equal(original.exitCode,null);
                                assert(fs.readFileSync(path.join(state,'active.json')).equals(acquired));
                                assert.throws(()=>{
                                    const fd=fs.openSync(path.join(outputs,'witness-material.bin'),'r+');
                                    fs.closeSync(fd);
                                },error=>['EBUSY','EACCES','EPERM'].includes(error.code));
                                if(noHandle){
                                    await pause(5250);
                                    assert.equal(original.exitCode,null);
                                    assert.equal(original.signalCode,null);
                                    assert(!fs.existsSync(path.join(outputs,'custodia-uscita-osservata.json')));
                                    assert(fs.readFileSync(path.join(state,'active.json')).equals(acquired));
                                }
                                return held;
                            }finally{
                                if(noHandle){
                                    // The fixture injected failure before creating any process.
                                    original.kill();
                                }else fs.writeFileSync(path.join(outputs,'exit.flag'),'normal original exit',{flag:'wx'});
                            }
                        })();
                        observation.catch(()=>{});
                    }
                });
                return ()=>{
                    awardCalls++;
                    if(mode!=='valid')return null;
                    assert.deepEqual(transcript,[
                        {status:'BOUND_WITNESS',reservation:collected.scope.reservation,parentPid:child.pid},
                        {status:'CUSTODY_WITNESS_COMPLETED',parentPid:child.pid}]);
                    return {action:'RELEASE',reservation:collected.scope.reservation,claimSha256:enrollment.claimSha256};
                };
            }});
        assert.equal(mode,'valid');
        assert.equal(result.parentExitCode,0);
        assert.equal(releases,1);
        assert(!fs.existsSync(path.join(state,'active.json')));
        const proof=fs.readFileSync(path.join(state,result.reservation+'-released.json'));
        assert.equal(JSON.parse(proof).parentExitCode,0);
        assert(fs.readFileSync(path.join(state,result.reservation+'-acquired.json')).equals(acquired));
        return {mode,starts,releases,stdoutFrames:transcript.length,passedFD3:true,sameCommandPipes:true,
            receiptSha256:sha(proof)};
    } catch(error){
        const expected={missingAcquire:/DECAM_FD3_ACQUIRE_AUTHORITY/,malformedFD3:/ORIGINAL_IDENTITY_FRAME_INVALID/,
                         wrongSubject:/DECAM_FD3_PARENT_EXIT_RETAINED/,missingRelease:/DECAM_FD3_RELEASE_REFUSED/,
                         interrupted:/DECAM_FD3_PARENT_EXIT_RETAINED/,noHandle:/DECAM_FD3_PARENT_EXIT_RETAINED/,
                         beforeCreation:/DECAM_FD3_PARENT_EXIT_RETAINED/};
        if(!Object.hasOwn(expected,mode))throw error;
        assert.match(error.message,expected[mode]);
        assert.equal(releases,0);
        if(mode==='missingAcquire'){
            assert.equal(starts,0);
            assert(!guard);
            return {mode,starts,releases};
        }
        assert.equal(starts,1);
        assert(fs.existsSync(path.join(state,'active.json')));
        assert(!fs.readdirSync(state).some(name=>name.endsWith('-released.json')));
        if(mode==='malformedFD3') assert(!fs.readdirSync(state).some(name=>name.endsWith('-original.json')));
        if(mode==='wrongSubject') assert.equal(transcript.length,0);
        if(mode==='missingRelease') assert.equal(child.exitCode,0);
        if(mode==='beforeCreation'){
            assert.equal(child.exitCode,17);
            assert.equal(awardCalls,0);
            assert(!fs.existsSync(path.join(outputs,'custodia-incerta.json')));
            return {mode,starts,releases,preservedReplicaReservation:true,enteredCreation:false,custodyWait:false};
        }
        if(mode==='noHandle'){
            const held=await observation;
            assert.equal(held.observedChildPid,null);
            assert.notEqual(child.signalCode,null);
            assert.equal(awardCalls,0);
            return {mode,starts,releases,preservedReplicaReservation:true,heldAcrossWaitInterval:true,
                writesDeniedWhileHeld:true,exitUnproven:true,stoppedFixtureOnly:true,awardCalls};
        }
        if(mode==='interrupted'){
            const held=await observation;
            const terminal=JSON.parse(fs.readFileSync(path.join(outputs,'custodia-uscita-osservata.json')));
            assert.equal(terminal.state,'EXIT_OBSERVED_RETAINED');
            assert.equal(terminal.exit.pid,held.observedChildPid);
            assert.equal(terminal.exit.originalHandleExitCode,37);
            assert.equal(terminal.releaseAuthorized,false);
            assert.equal(child.exitCode,41);
            assert.equal(awardCalls,0);
            return {mode,starts,releases,preservedReplicaReservation:true,heldWhileOriginalLived:true,
                writesDeniedWhileHeld:true,originalExitCode:37,parentExitCode:41,awardCalls};
        }
        return {mode,starts,releases,preservedReplicaReservation:true};
    } finally {
        if(child&&child.exitCode===null&&child.signalCode===null){
            if(!child.stdin.destroyed&&!child.stdin.writableEnded) child.stdin.end();
            await childDone;
        }
        if(guard&&guard.exitCode===null&&guard.signalCode===null){
            if(!guard.stdin.destroyed&&!guard.stdin.writableEnded) guard.stdin.end();
            await guardDone;
        }
        if(fs.existsSync(state)){
            for(const leaf of fs.readdirSync(state))fs.unlinkSync(path.join(state,leaf));
            fs.rmdirSync(state);
        }
        if(fs.existsSync(outputs)){
            for(const leaf of fs.readdirSync(outputs))fs.unlinkSync(path.join(outputs,leaf));
            fs.rmdirSync(outputs);
        }
        fs.rmdirSync(root);
    }
}

(async()=>{
    assert(!fs.existsSync(canonical));
    const results=[];
    for(const mode of ['valid','missingAcquire','malformedFD3','wrongSubject','missingRelease','interrupted',
                       'beforeCreation','noHandle']){
        results.push(await run(mode));
    }
    assert(!fs.existsSync(canonical));
    console.log(JSON.stringify({results,canonicalAdmissionRequested:false,pixInsightStarted:false,
        installedAdapterBytes:true,releaseAuthorizationSimulated:true},null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
