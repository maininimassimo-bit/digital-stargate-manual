'use strict';

const assert=require('node:assert/strict');
const {bindRun,productionRunner,localIdentity}=require('./sessione.cjs');
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const {launcher,userSid}=localIdentity(python);
assert.equal(launcher.pid,process.pid);
const parent={...launcher};
const signal=new AbortController().signal;
const usage={fixture:true};
const options={chain:{fixture:true}};
const bindings={usage,signal,operatorSid:userSid};
function controllerCase(failureMode){
    const steps=[];
    let disposed=0;
    const review={subjectSha256:'b'.repeat(64),enrollment:{sessionNonce:'a'.repeat(32)}};
    const policy='c'.repeat(64);
    const facts={...launcher,pid:launcher.pid+101};
    const functions={startDeployment(){},startOperator(){}};
    const run=bindRun({controller:'controller.py',
        readAuthority(chain){
            assert.equal(chain,options.chain);
            if(failureMode==='unreviewed')throw Error('UNREVIEWED');
            return review;
        },
        observeIdentity(){return {launcher,parent,userSid};},
        policy(){return policy;},
        async startBridge(configuration){
            steps.push('bridge launched');
            assert.deepEqual(configuration,{parent,nonce:review.enrollment.sessionNonce});
            return {...functions,facts,async bind(server){steps.push('bound');assert.equal(server.pid,launcher.pid+102);},
                async close(){steps.push('closed');disposed++;if(failureMode==='close' || failureMode==='controller')throw Error('CLOSE');}};
        },
        async startController({controller,config,signal}){
            steps.push('controller created');
            assert.equal(controller,'controller.py');
            assert.deepEqual(config,{nonce:review.enrollment.sessionNonce,policySha256:policy,
                subjectSha256:review.subjectSha256,launcher,bridge:facts,userSid});
            if(failureMode==='controller')throw Error('CONTROLLER_FAILED');
            return {...launcher,pid:launcher.pid+102};
        },
        async runNative(input,control){
            steps.push('native path entered');
            assert.equal(input,options);
            assert.equal(control.startDeployment,functions.startDeployment);
            assert.equal(control.startOperator,functions.startOperator);
            assert.deepEqual(control.parent.facts,parent);
            assert.equal(control.policySha256,policy);
            assert.equal(control.usage,usage);
            return 'fixture-result';
        },
    });
    return {run,steps,count:()=>disposed};
}

async function main(){
    const valid=controllerCase();
    assert.equal(await valid.run(options,bindings),'fixture-result');
    assert.deepEqual(valid.steps,['bridge launched','controller created','bound','native path entered','closed']);
    await assert.rejects(valid.run(options,bindings),/DECAM_ADMIN_SESSION_ONCE/);
    const closed=controllerCase('close');
    await assert.rejects(closed.run(options,bindings),/^Error: CLOSE$/);
    const failed=controllerCase('controller');
    await assert.rejects(failed.run(options,bindings),/CONTROLLER_FAILED/);
    assert.deepEqual(failed.steps,['bridge launched','controller created','closed']);
    assert.equal(failed.count(),1);
    const blocked=controllerCase('unreviewed');
    await assert.rejects(blocked.run(options,bindings),/UNREVIEWED/);
    assert.deepEqual(blocked.steps,[]);
    const ordinary=productionRunner(()=>{throw Error('Unexpected administrative controller');});
    await assert.rejects(ordinary({chain:{}},bindings),/DECAM_SERVICE_TRUST_OWNER_PENDING|DECAM_ADMIN_SESSION_ATTESTATION/);
    console.log(JSON.stringify({actualLauncherIdentity:true,actualLiveAuthorityRefusal:true,
        controllerAndBridgeBoundBeforeNativePath:true,unreviewedAuthorityRefusedBeforeBridge:true,
        failurePreservedDuringCleanup:true,successfulPathRequiresCleanBridge:true,oneShotSession:true,
        scmInvocationsSimulated:true,actualScmStarted:false,canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});