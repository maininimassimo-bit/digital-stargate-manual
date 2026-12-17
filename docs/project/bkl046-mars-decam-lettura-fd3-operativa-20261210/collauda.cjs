'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawn,spawnSync}=require('node:child_process');
const {once}=require('node:events');
const {createInterface}=require('node:readline');
const {OPERATION,inspectInstalled,loadAdapter,runBound,sha}=require('../BKL046-MARS-DECam-Custodia-Senza-Handle-20261209/operatore.cjs');
const {bindR4Reader}=require('./raccordo.cjs');

const python=process.argv[2];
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
    let guard,guardDone,child,childDone,transcript,acquired;
    let starts=0,releases=0,samples=0;
    let rejectedGrant=false,readerBinding;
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
    function invoke(verb, row){
        const outcome=spawnSync(python,[...base,entry,verb,state],
            {input:JSON.stringify(row),timeout:5000,maxBuffer:16384});
        if(outcome.status!==0) throw Error(outcome.stderr.toString());
        if(verb==='sample') samples++;
        return JSON.parse(outcome.stdout);
    }
    const reader=bindR4Reader({invoke(verb,row){
        if(verb==='sample') readerBinding=row;
        return invoke(verb,row);
    },request:'fd3-'+nonce(),nonce:nonce(),reviewedUi:{slot:221},
        invocations:{original:'fd3-original',gradientOnly:'fd3-gradient',gradientAndSources:'fd3-both'}});
    assert.throws(()=>reader.sample(),/DECAM_FD3_READER_UNBOUND/);
    try {
        const result=await runBound({startOriginal:reserve,python,subjectSha256:pin,
            authorizeAcquire:()=>mode==='missingAcquire'?null:claim,
            spawnParent(){
                starts++;
                child=spawn(python,[...base,entry,mode,state,mode==='wrongSubject'?'8'.repeat(64):pin],
                            {windowsHide:true,stdio:['pipe','pipe','pipe','pipe']});
                childDone=once(child,'close');
                child.stderr.on('data',data=>process.stderr.write(data));
                return child;
            },
            collectBound(ack){
                assert.equal(ack.pid,child.pid);
                const collected=reader.bind(ack);
                assert.throws(()=>reader.bind(ack),/DECAM_FD3_READER_ACK/);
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
                    if(row.status==='BOUND_WITNESS'){
                        assert.equal(reader.sample().originalParentPid,original.pid);
                        const changed={...readerBinding,grant:{...readerBinding.grant,originalSha256:'0'.repeat(64)}};
                        assert.throws(()=>invoke('sample',changed),/DECAM_R4_RECORD_PIN/);
                        rejectedGrant=true;
                        assert.equal(reader.sample().activeSha256,sha(acquired));
                        original.stdin.write('{"continue":"original-pipe"}\n');
                    }
                });
                return ()=>{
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
            receiptSha256:sha(proof),samples,rejectedGrant};
    } catch(error){
        const expected={missingAcquire:/DECAM_FD3_ACQUIRE_AUTHORITY/,malformedFD3:/ORIGINAL_IDENTITY_FRAME_INVALID/,
                         wrongSubject:/DECAM_FD3_PARENT_EXIT_RETAINED/,missingRelease:/DECAM_FD3_RELEASE_REFUSED/};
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
        fs.rmdirSync(root);
    }
}

(async()=>{
    assert(!fs.existsSync(canonical));
    const results=[];
    for(const mode of ['valid','wrongSubject','missingRelease']){
        results.push(await run(mode));
    }
    assert(!fs.existsSync(canonical));
    console.log(JSON.stringify({results,canonicalAdmissionRequested:false,pixInsightStarted:false,
        installedAdapterBytes:true,installedReaderCodeTestedAgainstReplica:true,releaseAuthorizationSimulated:true},null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
