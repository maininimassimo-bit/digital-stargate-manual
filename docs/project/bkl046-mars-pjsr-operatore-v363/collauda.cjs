'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const Module=require('node:module');
const {orchestrate,runCanonical,inspectCanonical}=require('./operatore.cjs');

const root=path.dirname(__dirname);
const authorityTests=path.join(root,'BKL046-MARS-PJSR-autorita-v360','collauda.cjs');
const source=fs.readFileSync(authorityTests);
const digest=raw=>crypto.createHash('sha256').update(raw).digest('hex');
assert.equal(digest(source),'91b00457bcf832aeca322262b8e4c4c967277a0b3e65e2d78b0b46b00c3903cf');
const fixture=new Module(authorityTests,module);
fixture.filename=authorityTests;
fixture._compile(source.toString('utf8').split('const tests=[];')[0]+'\nmodule.exports={setup};',authorityTests);
const {setup}=fixture.exports;
const python=process.argv[2];
const registry=path.join('K:/','DigitalStarGate','pixinsight-coordination-20261114-r1','state','active.json');
const before=fs.readFileSync(registry);

async function scenario(mode) {
    const temp=fs.mkdtempSync(path.join(__dirname,'tmp-'));
    const state=path.join(temp,'r4-fixture-state');
    const material=setup();
    const actions=[];
    const settings={state,python,
        guardianArgs:['-I','-S','-B',path.join(__dirname,'r4-fixture.py'),state],
        parentArgs:['-I','-S','-B',path.join(__dirname,'ingresso-fixture.py'),temp,mode],
        output:reservation=>path.join(temp,reservation),confirm:()=>true};
    const options={authorityConfig:material.config,request:material.start.request,nonce:material.start.nonce,
        async issuePermit(proposal){
            actions.push(proposal.action);
            const overrides=mode==='invalidAcquire'&&proposal.action==='ACQUIRE'?{expiresAtMs:Date.now()-1}:{};
            return material.sign(proposal,overrides);
        }};
    if(mode==='valid'){
        const result=await orchestrate(settings,options);
        assert.equal(digest(fs.readFileSync(path.join(state,result.reservation+'-released.json'))),result.releaseSha256);
        assert(!fs.existsSync(path.join(state,'active.json')));
        assert.deepEqual(actions,['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE']);
    }else{
        const reason=mode==='modifiedAfterChannel'?/PJSR_RELEASE_EXIT_READBACK/:/PJSR_AUTH_ACTION_EXPIRED/;
        await assert.rejects(orchestrate(settings,options),reason);
        if(mode==='modifiedAfterChannel'){
            assert(fs.existsSync(path.join(state,'active.json')));
            assert(!fs.readdirSync(state).some(name=>name.endsWith('-released.json')));
            assert.deepEqual(actions,['ACQUIRE','START_NATIVE','CLOSE_NATURAL']);
        }else{
            assert(!fs.existsSync(state));
            assert.deepEqual(actions,['ACQUIRE']);
        }
    }
    return {mode,actions,isolatedRelease:mode==='valid'};
}

(async()=>{
    const cases=[];
    for(const mode of ['valid','modifiedAfterChannel','invalidAcquire'])cases.push(await scenario(mode));
    const native=inspectCanonical();
    assert(native.preflightBlockers.includes('R4_ACTIVE_RESERVATION_PRESENT'));
    await assert.rejects(runCanonical(()=>{throw Error('UNEXPECTED_SIGNING');}),/PJSR_OPERATOR_PREFLIGHT_BLOCKED/);
    assert(fs.readFileSync(registry).equals(before));
    const report={schema:'BKL046_MARS_PJSR_OPERATOR_INTEGRATED_FIXTURE_V1',cases,actualR4WithIsolatedState:true,
        actualInheritedParentChannel:true,pjsrOutcomeSimulated:true,ephemeralEd25519Keys:true,
        canonicalPreflightRejectedOccupiedRegistry:true,canonicalUnchanged:true,admissionRequested:false,pixInsightStarted:false};
    const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');
    fs.writeFileSync(process.argv[3],raw,{flag:'wx',flush:true});
    console.log(digest(raw));
})().catch(err=>{process.stderr.write(String(err.stack));process.exitCode=1;});
