'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const {createHash}=require('node:crypto');
const path=require('node:path');
const vm=require('node:vm');
const {createRequire}=require('node:module');
const {bindDispatch,deploymentImage}=require('./consegna.cjs');
const source=path.resolve(__dirname,'../BKL046-MARS-DECam-Mandato-SCM-R5-20261210/collauda-mandato.cjs');
const original=fs.readFileSync(source);
assert.equal(createHash('sha256').update(original).digest('hex'),
    '0038e42ae92f51e298ad1e12a483032e9a3483433e4c8e68451cf993d609cd8b');
let code=original.toString('utf8').replace(/\r\n/g,'\n');

function replace(from,to) {
    assert.equal(code.split(from).length,2);
    code=code.replace(from,to);
}

replace("    fs.unlinkSync(path.join(dir,sessionNonce+'.json'));", `
    const policySha256='f'.repeat(64);
    const word={handoff,handoffSha256:received.handoffSha256,dispatcherSha256:dispatcherPin,
        installationSha256:'3498133e1d0ad24400a291f99f973a661381364bb60cf5c39331784f31073d39',
        sessionManifestSha256:sessionPin};
    const requestEnvelope=options=>({schema:'BKL046_DECAM_DEPLOYMENT_RESPONSE_R5_V1',
        job:received.request.toString('base64'),jobFileSha256:received.jobFileSha256,
        signedJobSha256:received.signedJobSha256,handoffSha256:received.handoffSha256,...options});
    const failNextSignedJob=()=>{
        const job=JSON.parse(received.request);
        const packet=Buffer.from(job.job,'base64');
        const signed=JSON.parse(packet);
        signed.body.reservation='00000000-0000-4000-8000-000000000022';
        const altered=Buffer.from(JSON.stringify(signed));
        job.job=altered.toString('base64');
        const wrapped=Buffer.from(JSON.stringify(job));
        return {job:wrapped.toString('base64'),jobFileSha256:hash(wrapped),signedJobSha256:hash(altered)};
    };
    let transfers=0,starts=0;
    const run=(edit={},outer={},flags={})=>bindDispatch({chain:inputs,trustObservation,policySha256,
        startDeployment(delivery){
            transfers++;
            assert.equal(delivery.requestSha256,hash(delivery.request));
            assert.equal(delivery.imagePathSha256,deploymentImage(delivery.requestSha256,policySha256));
            assert(Buffer.from(JSON.parse(delivery.request).handoff,'base64').equals(handoff));
            flags.cancel?.();
            return {...delivery,response:Buffer.from(JSON.stringify(requestEnvelope(edit))),
                exitCode:0,serviceStopped:true,service:'DSGDecamV4Deployment',...outer};
        },
        startOperator(next){
            starts++;
            assert(next.job.equals(received.request)&&next.handoff.equals(handoff));
            return {started:true};
        },
        verifyJob:job=>verifyJob({...options,...job},inputs.trustSha256),
        clock:flags.clock,
    });
    const good=run();
    assert.deepEqual(await good(word),{started:true});
    await assert.rejects(good(word),/DECAM_DEPLOYMENT_LINK_DISPATCH/);
    await assert.rejects(run({}, {serviceStopped:false})(word),/DECAM_DEPLOYMENT_LINK_RECEIPT/);
    await assert.rejects(run({}, {imagePathSha256:'a'.repeat(64)})(word),/DECAM_DEPLOYMENT_LINK_RECEIPT/);
    await assert.rejects(run({handoffSha256:'0'.repeat(64)})(word),/DECAM_DEPLOYMENT_LINK_RESPONSE/);
    await assert.rejects(run(failNextSignedJob())(word),/DECAM_SCM_JOB_SIGNATURE/);
    await assert.rejects(run({}, {}, {clock:()=>Date.now()+120000})(word),/DECAM_DEPLOYMENT_LINK_SCOPE/);
    const abort=new AbortController();
    await assert.rejects(run({}, {}, {cancel:()=>abort.abort()})({...word,signal:abort.signal}),
        /DECAM_DEPLOYMENT_LINK_RECEIPT/);
    assert.equal(starts,1);
    assert.equal(transfers,7);
    fs.unlinkSync(path.join(dir,sessionNonce+'.json'));`);

replace('    console.log(JSON.stringify({ actualArbRqEnrollmentAndOwnerSignatures: true, ephemeralKeys: true,',
    '    console.log(JSON.stringify({ actualArbRqEnrollmentAndOwnerSignatures: true, ephemeralKeys: true,'+
    ' launcherTransferVerified:true, scmImagePathCrossChecked:true, wrongServiceReceiptBlocked:true, forgedJobBlocked:true,'+
    ' abortAndExpiryBeforeOperatorStartBlocked:true,');
replace('} finally {\n    fs.rmdirSync(work);\n}', '} finally {\n    if(fs.readdirSync(work).length===0) fs.rmdirSync(work);\n}');

const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const {spawnSync}=require('node:child_process');
const dispatcher=path.resolve(__dirname,'../BKL046-MARS-DECam-Dispatch-Deployment-R5-20261210/dispatcher.py');
const pythonHash=spawnSync(python,['-I','-S','-B','-c',
    'import hashlib,runpy,sys; print(hashlib.sha256(runpy.run_path(sys.argv[1])["image_path"](sys.argv[2],sys.argv[3]).encode()).hexdigest())',
    dispatcher,'1'.repeat(64),'2'.repeat(64)],{encoding:'utf8',timeout:5000});
assert.equal(pythonHash.status,0,pythonHash.stderr);
assert.equal(pythonHash.stdout.trim(),deploymentImage('1'.repeat(64),'2'.repeat(64)));
vm.runInThisContext('(async function(require,__dirname,bindDispatch,deploymentImage){'+code+'\n})',
    {filename:source})(createRequire(source),path.dirname(source),bindDispatch,deploymentImage).catch(error=>{
    console.error(error);
    process.exitCode=1;
});