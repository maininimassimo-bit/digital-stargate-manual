'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawn,spawnSync}=require('node:child_process');
const {once}=require('node:events');
const {createInterface}=require('node:readline');
const {bindChallengeFactory,respondWindowChallenge}=require('./osservatore.cjs');

const [python,sid]=process.argv.slice(2);
const digest=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const pythonSha='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
assert.equal(digest(fs.readFileSync(python)),pythonSha);
const args=['-I','-S','-B'];
const current='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/CURRENT.json';
const active=path.join(path.dirname(current),'state','active.json');
const witness=path.join(__dirname,'..','BKL046-MARS-DECam-Osservatore-Firmato-20261209','testimone.py');
const probe=path.join(__dirname,'..','BKL046-MARS-DECam-chiusura-custodita-20261203','finestra-prova.py');
assert.equal(digest(fs.readFileSync(probe)),'4b9b7a63b911c54d14f673bfb28849bd1aeebbb393984d2c3e2f3d71a0dbeca2');
const OPERATION='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';

function launch(file,options=[]){
    const child=spawn(python,[...args,file,...options],{stdio:['pipe','pipe','inherit'],windowsHide:true});
    const done=once(child,'close');
    const io=createInterface({input:child.stdout});
    const trace=[];
    io.on('line',line=>{
        const {status,reason}=JSON.parse(line);
        trace.push(reason ? status+': '+reason : status);
    });
    const lines=io[Symbol.asyncIterator]();
    child.stdin.on('error',()=>{});
    done.catch(()=>{});
    return {
        child,done,trace,
        send(row){child.stdin.write(JSON.stringify(row)+'\n');},
        async next(status){
            let timer;
            try{
                const item=await Promise.race([lines.next(),new Promise((_,reject)=>{
                    timer=setTimeout(()=>reject(Error('DECAM_OBSERVER_FIXTURE_TIMEOUT:'+status)),9000);
                })]);
                assert(!item.done);
                const row=JSON.parse(item.value);
                if(status)assert.equal(row.status,status,row.reason);
                return row;
            }finally{clearTimeout(timer);}
        },
        async stop(){
            io.close();
            if(child.exitCode===null&&child.signalCode===null)child.kill();
            await done.catch(()=>{});
        }
    };
}

async function trial(mode,facts,currentSha256){
    const nonce=crypto.randomBytes(16).toString('hex');
    const enrollmentNonce=crypto.randomBytes(16).toString('hex');
    const endpoint='\\\\.\\pipe\\DSG-MARS-DECAM-Observer-v3-fixture-'+enrollmentNonce;
    const key=crypto.generateKeyPairSync('ed25519');
    const publicSha=digest(key.publicKey.export({type:'spki',format:'der'}));
    const subjectSha256='a'.repeat(64),reservation=crypto.randomUUID();
    const lease={operation:OPERATION,reservation,originalParentPid:process.pid,
        originalParentFiletime:'134400010000000000',session:facts.session,currentSha256,
        activeSha256:'c'.repeat(64),originalSha256:'d'.repeat(64)};
    const ticket={...facts,operation:OPERATION,reservation,originalParentPid:process.pid,imageSha256:pythonSha,
        bindingSha256:'1'.repeat(64),terminalSha256:'2'.repeat(64),frameSha256:'3'.repeat(64),request:'fixture-orion',nonce};
    const prepare=bindChallengeFactory({subjectSha256,observerPublicKey:key.publicKey,observerKeySha256:publicSha,
        readLease:()=>({...lease})});
    const observed=launch(path.join(__dirname,'fixture.py'),['observer',endpoint,sid]);
    const signer=launch(path.join(__dirname,'fixture.py'),['service',endpoint,sid]);
    let acknowledged=0,produced=0,previous=null;
    try {
        const [observerIdentity,serviceIdentity]=await Promise.all([observed.next('IDENTITY'),signer.next('IDENTITY')]);
        assert.equal(observerIdentity.facts.pid,observed.child.pid);
        assert.equal(serviceIdentity.facts.pid,signer.child.pid);
        const observer={facts:observerIdentity.facts,imageSha256:pythonSha};
        const service={facts:serviceIdentity.facts,imageSha256:pythonSha};
        const first=prepare(ticket);
        const argumentsForPipe={enrollment_nonce:enrollmentNonce,observer,service,scope:first.challenge.scope};
        observed.send({...argumentsForPipe,enrollment_expires:Date.now()+25000});
        if(mode==='service-filetime'){
            signer.send({...argumentsForPipe,observer:{...observer,facts:{...observer.facts,creationFiletime:'1'}}});
        }else signer.send(argumentsForPipe);
        for(let index=0;index<3;index++){
            assert.equal((await observed.next('READY')).index,index);
            const {challenge,verify}=index===0 ? first : prepare(ticket);
            signer.send({challenge});
            if(mode==='service-filetime'){
                const denied=await signer.next('RETAINED');
                assert.match(denied.reason,/DECAM_OBSERVER_PIPE_PROCESS/);
                assert.equal((await signer.done)[0],13);
                return {mode,produced,acknowledged};
            }
            const request=await observed.next('CHALLENGE');
            assert.deepEqual(request.challenge,challenge);
            if(!(mode==='response-replayed'&&index===1)){
                previous=respondWindowChallenge(request.challenge,{
                    subjectSha256,readLease:()=>({...lease}),readExpectedWindow:()=>ticket,
                    verifyWin32:row=>spawnSync(python,[...args,probe,JSON.stringify(row)],{timeout:4000}).status===0,
                    sign:raw=>crypto.sign(null,raw,key.privateKey)
                });
                produced++;
            }
            observed.send({signed:previous.toString('base64')});
            const signed=await signer.next('PROOF');
            const packet=Buffer.from(signed.packet,'base64');
            if(mode==='response-replayed'&&index===1){
                assert.throws(()=>verify(packet),/DECAM_WINDOW_WITNESS_PROOF_SCOPE/);
                signer.send({verified:false});
                assert.match((await signer.next('RETAINED')).reason,/PJSR_BROKER_PIPE_REPLY_UNVERIFIED/);
                await observed.next('RETAINED');
                return {mode,produced,acknowledged};
            }
            assert.equal(verify(packet),true);
            assert.throws(()=>verify(packet),/DECAM_WINDOW_WITNESS_CHALLENGE_CONSUMED/);
            signer.send({verified:true});
            assert.equal((await signer.next('ACKNOWLEDGED')).index,index);
            acknowledged++;
        }
        await Promise.all([signer.next('DONE'),observed.next('DONE')]);
        assert.equal((await signer.done)[0],0);
        assert.equal((await observed.done)[0],0);
        return {mode,produced,acknowledged};
    } catch(error) {
        error.message+=' [mode='+mode+', observer='+observed.trace.join('/')+', service='+signer.trace.join('/')+']';
        throw error;
    } finally {
        await Promise.all([observed.stop(),signer.stop()]);
    }
}

async function main(){
    const before=fs.readFileSync(current);
    assert(!fs.existsSync(active));
    const window=launch(witness);
    try {
        const facts=await window.next();
        assert.equal(window.child.pid,facts.pid);
        const cases=[];
        for(const mode of ['valid','service-filetime','response-replayed'])cases.push(await trial(mode,facts,digest(before)));
        assert.deepEqual(cases.map(row=>row.acknowledged),[3,0,1]);
        assert(fs.readFileSync(current).equals(before));
        assert(!fs.existsSync(active));
        console.log(JSON.stringify({cases,actualWin32HwndReadback:true,independentPipeProcesses:true,
            actualSignedResponse:true,ephemeralObserverKey:true,simulatedR4Binding:true,
            serviceSessionZeroQualified:false,canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
    } finally {
        await window.stop();
    }
}

main().catch(error=>{console.error(error);process.exitCode=1;});
