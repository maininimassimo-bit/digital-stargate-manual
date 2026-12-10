'use strict';

const assert=require('node:assert/strict');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const {createHash}=require('node:crypto');
const {compose,installedCandidate,imagePathSha256}=require('./avvio-scm.cjs');
const candidate=installedCandidate();
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const dispatcher=path.resolve(__dirname,'../BKL046-MARS-DECam-Pacchetto-SCM-V4-R4-20261210/dispatcher.py');
const comparison=spawnSync(python,['-I','-S','-B','-c',
    'import runpy,sys; print(runpy.run_path(sys.argv[1])["image_path"]("a"*64,"b"*64))',dispatcher],
    {windowsHide:true});
assert.equal(comparison.status,0);
assert.equal(imagePathSha256('a'.repeat(64),'b'.repeat(64)),
    createHash('sha256').update(comparison.stdout.toString().trim()).digest('hex'));

async function run(mode){
    const events=[];
    const operation='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',session=2;
    const reservation='00000000-0000-4000-8000-000000000033';
    const facts=(pid,part)=>({pid,session,creationFiletime:'13440001000000000'+part});
    const caller=facts(process.pid,1),guardian=facts(process.pid+1,2),originalParent=facts(process.pid+2,3);
    const peer=pid=>({facts:{...facts(pid,4),exe:'C:/Fixture/python.exe'},imageSha256:'8'.repeat(64)});
    const scope={operation,reservation,session,request:'fixture-orion',originalParentPid:originalParent.pid,
        originalParentFiletime:originalParent.creationFiletime,descriptorSha256:'3'.repeat(64)};
    const grant={operation,reservation,milestone:'BKL-046',guardianPid:guardian.pid,currentSha256:'b'.repeat(64),
        r4ManifestSha256:'c'.repeat(64),activeSha256:'d'.repeat(64),originalSha256:'e'.repeat(64)};
    const claim={action:'ACQUIRE',claimSha256:'1'.repeat(64),sessionNonce:'2'.repeat(32)};
    const service=peer(process.pid+5);
    let drift=false,dispatchCalls=0;
    const transport={
        async parkTransport(input){
            assert.equal(input.nonce,claim.sessionNonce);
            events.push('parkBridge');
            return {bridge:peer(process.pid+3),async bindServer({server}){
                assert.equal(server,service.facts.pid);events.push('bindBridge');return service;
            }};
        },
        bindSessionSigner(){
            return ()=>async request=>{events.push(request.action);return Buffer.from('receipt');};
        }
    };
    const scm=compose({...candidate,transport},{chain:{},parent:peer(process.pid),
        bound:{scope,grant,guardian_pid:guardian.pid,nonce:'f'.repeat(32)},
        access:{caller,guardian,originalParent,accessMask:0x101000},
        acknowledgement:{status:'ORIGINAL_BOUND',pid:originalParent.pid,
            callerPid:caller.pid,creationFiletime:originalParent.creationFiletime},
        usage:{enrolled:'O:/enrolled',actions:'O:/actions',enrolled_id:['1','2','3'],actions_id:['4','5','6']},
        scope,claim,live:()=>true,readLease:()=>({...scope,...grant,activeSha256:drift?'0'.repeat(64):grant.activeSha256}),
        operatorSid:'S-1-5-21-1-2-3-4',
        async parkObserver(){events.push('parkObserver');return {identity:peer(process.pid+4),
            async bindService(row){assert.equal(row,service);events.push('bindObserver');}};},
        async dispatch(request){
            dispatchCalls++;
            events.push('dispatch');
            if(mode==='drift')drift=true;
            const body=JSON.parse(request.handoff);
            assert.equal(body.bridge.facts.pid,process.pid+3);
            assert.equal(body.observer.facts.pid,process.pid+4);
            assert.equal(body.acquisitionSha256,claim.claimSha256);
            const jobSha256='7'.repeat(64),handoffSha256=request.handoffSha256;
            return {pid:service.facts.pid,dispatcherSha256:request.dispatcherSha256,jobSha256,
                handoffSha256:mode==='wrong'?'0'.repeat(64):handoffSha256,
                scmImagePathSha256:imagePathSha256(jobSha256,handoffSha256)};
        }
    });
    try{
        scm.prepare();
        if(mode==='happy'){
            assert.equal((await scm.issue({action:'START_NATIVE'})).toString(),'receipt');
            assert.equal((await scm.issue({action:'CLOSE_NATURAL'})).toString(),'receipt');
            assert.deepEqual(events,['parkBridge','parkObserver','dispatch','bindBridge','bindObserver',
                'START_NATIVE','CLOSE_NATURAL']);
        }else{
            await assert.rejects(scm.issue({action:'START_NATIVE'}),
                mode==='wrong'?/DECAM_SCM_SESSION_DISPATCH_RECEIPT/:/DECAM_SCM_SESSION_R4_SCOPE/);
            assert.deepEqual(events,['parkBridge','parkObserver','dispatch']);
        }
        await assert.rejects(scm.issue({action:'START_NATIVE'}),/DECAM_SCM_SESSION_(ACTION|FENCED)/);
        assert.equal(dispatchCalls,1);
    }finally{
        await scm.close();
    }
}

(async()=>{
    for(const mode of ['happy','wrong','drift'])await run(mode);
    console.log(JSON.stringify({actualPackagePinsChecked:true,scmImagePathMatchedPython:true,
        oneDispatchPerAttempt:true,bridgeAndObserverBoundBeforeStart:true,wrongReceiptRefused:true,
        leaseDriftRefused:true,retryRefused:true,scmAndObserverSimulated:true,
        canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
