'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const Module=require('node:module');
const {spawn}=require('node:child_process');
const {bindChannel}=require('./canale.cjs');

const repo=path.dirname(__dirname);
const authorityTests=path.join(repo,'BKL046-MARS-PJSR-autorita-terminale-v378','collauda.cjs');
const source=fs.readFileSync(authorityTests);
const digest=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const PIN_AUTH_TESTS='0e404e681338e80fe63954e80e18f16be162595bb1aa3fdf2cc3f1aed0a6430e';
assert.equal(digest(source),PIN_AUTH_TESTS);
const fixtureSource=source.toString('utf8').split('const tests=[];')[0];
const fixture=new Module(authorityTests,module);
fixture.filename=authorityTests;
fixture._compile(fixtureSource+'\nmodule.exports={setup,begin,canonical};',authorityTests);
const {setup,begin,canonical}=fixture.exports;
const bytes=value=>Buffer.from(canonical(value));
const python=process.argv[2];
const registry=path.join('K:/','DigitalStarGate','pixinsight-coordination-20261114-r1','state','active.json');
const before=fs.readFileSync(registry);

async function scenario(mode) {
    const test=setup();
    const authority=begin(test);
    const start=test.start;
    const close={...test.close};
    const {operation,reservation,session,request,nonce,descriptorSha256}=start;
    const binding={operation,reservation,session,request,nonce,descriptorSha256};
    const outcomeBase={scope:binding,exit:{pid:close.window.pid,creationFiletime:close.window.creationFiletime,exitCode:0,windowGone:true},
        frameSha256:close.frameSha256,sourceSha256:start.sourceSha256,startIntentSha256:close.startIntentSha256,closeIntentSha256:'d'.repeat(64)};
    if(mode!=='historicOutcome')outcomeBase.terminalEvidenceSha256=
        mode==='wrongTerminalOutcome'?'0'.repeat(64):close.terminalEvidenceSha256;
    if(mode==='historicClose')delete close.terminalEvidenceSha256;
    const outcome={...outcomeBase,nativeExitSha256:digest(bytes(outcomeBase))};
    if(mode==='alteredOutcome') outcome.exit.pid++;
    let valid=true;
    const child=spawn(python,['-I','-S','-B',path.join(__dirname,'testimone-canale.py')],
                      {stdio:['pipe','pipe','pipe'],shell:false});
    let trace='';
    child.stderr.on('data',data=>{trace=(trace+data.toString()).slice(-8192);});
    const result=new Promise((resolve,reject)=>{
        child.once('error',reject);
        child.once('close',(code,signal)=>resolve({code,signal}));
    });
    const driver=bindChannel(child,{binding,guard:()=>valid,authority,
        async issuePermit(proposal){
            if(mode==='driftDuringSigning') valid=false;
            if(mode==='alteredReply') child.stdin.write(JSON.stringify({
                protocol:'BKL046_MARS_PARENT_AUTHORITY_PIPE_V1',sequence:1,verb:'START_NATIVE',
                requestSha256:'0'.repeat(64),result:null,error:null})+'\n');
            return test.sign(proposal);
        }});
    child.stdin.write(JSON.stringify({operator:process.pid,reservation,mode,start,close,outcome})+'\n');
    const sent=await result;
    assert.equal(sent.signal,null);
    if(mode==='valid'){
        assert.equal(sent.code,0,trace);
        const observed=driver.outcome();
        assert.equal(canonical(observed.body),canonical(outcome));
        assert.equal(observed.closeRequestSha256,digest(bytes(close)));
    }else{
        assert.equal(sent.code,13,trace);
        assert.throws(()=>driver.outcome(),/PJSR_CHANNEL_OUTCOME_UNAVAILABLE/);
        if(mode==='alteredReply') assert.match(trace,/MARS_AUTH_PIPE_(CORRELATION|FRAME)/);
    }
    return {mode,candidateAccepted:mode==='valid',exitCode:sent.code};
}

(async()=>{
    const cases=[];
    for(const mode of ['valid','outOfOrder','alteredOutcome','historicOutcome','wrongTerminalOutcome','historicClose','driftDuringSigning','alteredReply'])
        cases.push(await scenario(mode));
    assert(fs.readFileSync(registry).equals(before));
    const report={schema:'BKL046_MARS_PJSR_INHERITED_AUTHORITY_CHANNEL_FIXTURE_V1',
        cases,pythonAndNodeProcessesUsed:true,ephemeralEd25519Keys:true,
        canonicalUnchanged:true,admissionRequested:false,pixInsightStarted:false};
    const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');
    fs.writeFileSync(process.argv[3],raw,{flag:'wx',flush:true});
    console.log(digest(raw));
})().catch(err=>{process.stderr.write(String(err.stack));process.exitCode=1;});
