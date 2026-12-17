'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const Module=require('node:module');
const {spawn}=require('node:child_process');
const readline=require('node:readline');
const {bindEvidence,releaseAfterEvidence}=require('./rilascio.cjs');

const root=path.dirname(__dirname);
const authorityTests=path.join(root,'BKL046-MARS-PJSR-autorita-v360','collauda.cjs');
const source=fs.readFileSync(authorityTests);
const digest=raw=>crypto.createHash('sha256').update(raw).digest('hex');
assert.equal(digest(source),'91b00457bcf832aeca322262b8e4c4c967277a0b3e65e2d78b0b46b00c3903cf');
const fixture=new Module(authorityTests,module);
fixture.filename=authorityTests;
fixture._compile(source.toString('utf8').split('const tests=[];')[0]+'\nmodule.exports={setup,begin,canonical};',authorityTests);
const {setup,begin,canonical}=fixture.exports;
const bytes=value=>Buffer.from(canonical(value));
const python=process.argv[2];
const registry=path.join('K:/','DigitalStarGate','pixinsight-coordination-20261114-r1','state','active.json');
const before=fs.readFileSync(registry);

function start(script,args=[]) {
    const child=spawn(python,['-I','-S','-B',path.join(__dirname,script),...args],
                      {stdio:['pipe','pipe','pipe'],shell:false});
    child.stdin.on('error',()=>{});
    child.stderr.resume();
    const lines=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
    const done=new Promise((resolve,reject)=>{
        child.once('error',reject);
        child.once('close',(code,signal)=>resolve({code,signal}));
    });
    function send(data){child.stdin.write(data+'\n');}
    async function read(){
        let timer;
        try{
            const row=await Promise.race([lines.next(),new Promise((_,reject)=>{
                timer=setTimeout(()=>reject(Error('TEST_CHILD_READ_TIMEOUT')),6000);
            })]);
            if(row.done)throw Error('TEST_CHILD_ENDED');
            return JSON.parse(row.value);
        }finally{clearTimeout(timer);}
    }
    return {child,done,send,read};
}

async function scenario(mode) {
    const temp=fs.mkdtempSync(path.join(__dirname,'tmp-'));
    const folder=path.join(temp,'r4-fixture-state');
    const guard=start('r4-fixture.py',[folder]);
    let parent,commonCalls=0,outcome=false;
    try{
        const ready=await guard.read();
        assert.equal(ready.status,'LEASE_READY');
        const reservation=ready.reservation;
        parent=start('testimone-padre.py');
        const original=await parent.read();
        assert.equal(original.pid,parent.child.pid);
        guard.send(JSON.stringify({command:'BIND_ORIGINAL',pid:original.pid,creationFiletime:original.creationFiletime}));
        assert.equal((await guard.read()).status,'ORIGINAL_BOUND');
        const file=name=>path.join(folder,reservation+'-'+name+'.json');
        const data=name=>fs.readFileSync(file(name));
        const active=()=>fs.readFileSync(path.join(folder,'active.json'));
        const originalRaw=data('original'),acquired=data('acquired');
        function readLease(){
            assert(active().equals(acquired));
            const parsed=JSON.parse(acquired);
            assert.equal(parsed.coordinatorPid,guard.child.pid);
            return {operation:parsed.operation,reservation:parsed.reservation,session:original.session,
                    activeSha256:digest(acquired),originalSha256:digest(data('original'))};
        }
        const lease=readLease();
        const c=setup();
        const binding={operation:lease.operation,reservation,session:lease.session,request:c.start.request,
                       nonce:c.start.nonce,descriptorSha256:c.start.descriptorSha256};
        const evidence=path.join(temp,reservation);
        fs.mkdirSync(evidence);
        const write=(name,raw)=>fs.writeFileSync(path.join(evidence,name),raw,{flag:'wx',flush:true});
        const sourceRaw=Buffer.from('isolated no-data script fixture');
        const startRequest={...c.start,...binding,sourceSha256:digest(sourceRaw),activeSha256:lease.activeSha256,
                            originalSha256:lease.originalSha256,
                            argv:[...c.start.argv.slice(0,5),'-r=O:\\BKL046-MARS-PJSR-ingresso-nativo-v354\\runs\\'+reservation+'\\witness.js']};
        write('witness.js',sourceRaw);
        const startRaw=bytes(startRequest);
        write('start-intent.json',startRaw);
        const close={...c.close,...binding,originalSha256:lease.originalSha256,
                     startIntentSha256:digest(startRaw),window:{...c.close.window,session:binding.session}};
        const closeRow={schema:'BKL046_PJSR_CLOSE_INTENT_V1',operation:binding.operation,reservation,
                        request:binding.request,session:binding.session,activeSha256:lease.activeSha256,
                        originalSha256:lease.originalSha256,frameSha256:close.frameSha256,window:close.window};
        const closeRaw=Buffer.concat([bytes(closeRow),Buffer.from('\n')]);
        write('close-intent.json',closeRaw);
        const facts={scope:binding,exit:{pid:close.window.pid,creationFiletime:close.window.creationFiletime,
                     exitCode:0,windowGone:true},frameSha256:close.frameSha256,
                     sourceSha256:startRequest.sourceSha256,startIntentSha256:digest(startRaw),
                     closeIntentSha256:digest(closeRaw)};
        const rawExit=bytes(facts);
        write('native-exit.json',rawExit);
        const candidate={body:{...facts,nativeExitSha256:digest(rawExit)},closeRequestSha256:digest(bytes(close))};
        const verifyEvidence=bindEvidence(evidence,binding);
        c.config.verifyExit=(req,witness)=>req.nativeExitSha256===verifyEvidence(candidate,lease).nativeExitSha256&&
            witness.pid===facts.exit.pid&&witness.creationFiletime===facts.exit.creationFiletime;
        const authority=begin(c);
        c.setLease(lease);
        authority.consume(startRequest,c.sign(startRequest));
        authority.consume(close,c.sign(close));
        if(mode!=='parentStillLive'){
            parent.send('done');
            assert.equal((await parent.done).code,0);
        }
        if(mode==='alteredExit')fs.appendFileSync(path.join(evidence,'native-exit.json'),' ');
        const controls={
            send:value=>{commonCalls++;guard.send(JSON.stringify(value));},
            receive:async wanted=>{
                const response=await guard.read();
                assert.equal(response.status,wanted);
                if(mode==='lostReply') throw Error('TEST_RESPONSE_LOST_AFTER_R4_RELEASE');
                return response;
            },
            done:mode==='missingGuardianExit'?new Promise(()=>{}):guard.done,readReleased:()=>data('released'),
            readRecords:()=>({acquired:data('acquired'),original:data('original'),
                              active:fs.existsSync(path.join(folder,'active.json'))?active():null})
        };
        try {
            const result=await releaseAfterEvidence({guardian:controls,parent:parent.child,lease,candidate,readLease,
                verifyEvidence,authority,issuePermit:async req=>{
                    if(mode==='changedDuringSignature')fs.appendFileSync(path.join(evidence,'witness.js'),' ');
                    return c.sign(req);
                }});
            assert.equal(mode,'valid');
            assert.equal(result.releaseSha256,digest(data('released')));
            outcome=true;
        }catch(error){
            const reasons={parentStillLive:'PJSR_RELEASE_PARENT_EXIT',alteredExit:'PJSR_RELEASE_EXIT_READBACK',
                           changedDuringSignature:'PJSR_RELEASE_SOURCE_READBACK',lostReply:'TEST_RESPONSE_LOST_AFTER_R4_RELEASE',missingGuardianExit:'PJSR_RELEASE_GUARDIAN_EXIT_UNCONFIRMED'};
            assert.equal(error.message,reasons[mode],error.stack);
        }
        if(commonCalls>0) await guard.done;
        const released=fs.existsSync(file('released'));
        assert.equal(released,mode==='valid'||mode==='lostReply'||mode==='missingGuardianExit');
        assert.equal(commonCalls,released?1:0);
        assert.equal(fs.existsSync(path.join(folder,'active.json')),!released);
        assert(originalRaw.equals(data('original'))&&acquired.equals(data('acquired')));
        return {mode,commonCalls,released,confirmedByOperator:outcome,originalRecordsPreserved:true};
    }finally{
        if(parent){parent.child.stdin.end();await parent.done;}
        guard.child.stdin.end();
        await guard.done;
    }
}

(async()=>{
    const cases=[];
    for(const mode of ['valid','parentStillLive','alteredExit','changedDuringSignature','lostReply','missingGuardianExit'])
        cases.push(await scenario(mode));
    assert(fs.readFileSync(registry).equals(before));
    const report={schema:'BKL046_MARS_PJSR_R4_RELEASE_FIXTURE_V1',cases,actualR4WithIsolatedState:true,
        exitArtifactSimulated:true,originalParentProcessReal:true,ephemeralEd25519Keys:true,
        canonicalUnchanged:true,admissionRequested:false,pixInsightStarted:false};
    const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');
    fs.writeFileSync(process.argv[3],raw,{flag:'wx',flush:true});
    console.log(digest(raw));
})().catch(err=>{process.stderr.write(String(err.stack));process.exitCode=1;});
