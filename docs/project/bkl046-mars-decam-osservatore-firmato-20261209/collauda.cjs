'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawn,spawnSync}=require('node:child_process');
const {once}=require('node:events');
const {createInterface}=require('node:readline');
const {bindRemoteWindowVerifier,respondWindowChallenge}=require('./osservatore.cjs');

const python=process.argv[2];
const digest=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const pyPin='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const probe=path.join(__dirname,'..','BKL046-MARS-DECam-chiusura-custodita-20261203','finestra-prova.py');
assert.equal(digest(fs.readFileSync(python)),pyPin);
assert.equal(digest(fs.readFileSync(probe)),'4b9b7a63b911c54d14f673bfb28849bd1aeebbb393984d2c3e2f3d71a0dbeca2');
const args=['-I','-S','-B'];
const current='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/CURRENT.json';
const active=path.join(path.dirname(current),'state','active.json');

async function main(){
    const before=fs.readFileSync(current);
    assert(!fs.existsSync(active));
    const processWitness=spawn(python,[...args,path.join(__dirname,'testimone.py')],
        {stdio:['ignore','pipe','inherit'],windowsHide:true});
    const done=once(processWitness,'close');
    let timer;
    try {
        const lines=createInterface({input:processWitness.stdout});
        const [[line]]=await Promise.race([
            Promise.all([once(lines,'line')]),
            new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('WINDOW_FIXTURE_TIMEOUT')),7000);})
        ]);
        clearTimeout(timer);
        const facts=JSON.parse(line);
        assert.equal(processWitness.pid,facts.pid);
        const operation='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
        const reservation=crypto.randomUUID();
        const subjectSha256='a'.repeat(64);
        const keys=crypto.generateKeyPairSync('ed25519');
        const observerKeySha256=digest(keys.publicKey.export({format:'der',type:'spki'}));
        const lease={operation,reservation,originalParentPid:process.pid,originalParentFiletime:'134400010000000000',
            session:facts.session,currentSha256:digest(before),activeSha256:'c'.repeat(64),originalSha256:'d'.repeat(64)};
        const ticket={...facts,operation,reservation,originalParentPid:lease.originalParentPid,imageSha256:pyPin,
            bindingSha256:'1'.repeat(64),terminalSha256:'2'.repeat(64),frameSha256:'3'.repeat(64),request:'fixture-orion',
            nonce:crypto.randomBytes(16).toString('hex')};
        const readLease=()=>({...lease});
        const verifyWin32=row=>spawnSync(python,[...args,probe,JSON.stringify(row)],{timeout:5000}).status===0;
        const sign=value=>crypto.sign(null,value,keys.privateKey);
        const response=(challenge,overrides={})=>respondWindowChallenge(challenge,{
            subjectSha256,readLease,readExpectedWindow:()=>ticket,verifyWin32,sign,...overrides
        });
        const bind=(exchange,overrides={})=>bindRemoteWindowVerifier({
            subjectSha256,observerPublicKey:keys.publicKey,observerKeySha256,readLease,exchange,...overrides
        });
        let captured;
        assert.equal(bind(challenge=>captured=response(challenge))(ticket),true);
        const cases=['bound-window'];
        const reject=(name,action,pattern)=>{
            assert.throws(action,pattern);
            cases.push(name);
        };
        reject('same-ticket-replayed',()=>bind(()=>captured)(ticket),/DECAM_WINDOW_WITNESS_PROOF_SCOPE/);
        reject('key-pin-mismatch',()=>bind(response,{observerKeySha256:'0'.repeat(64)}),
            /DECAM_WINDOW_WITNESS_KEY_PIN/);
        const wrongWindow={...ticket,hwnd:1};
        reject('unobserved-hwnd',()=>bind(challenge=>response(challenge,{readExpectedWindow:()=>wrongWindow}))(wrongWindow),
            /DECAM_WINDOW_WITNESS_LOCAL_READBACK/);
        reject('altered-frame',()=>bind(challenge=>response(challenge,{readExpectedWindow:()=>({...ticket,
            frameSha256:'0'.repeat(64)})}))(ticket),/DECAM_WINDOW_WITNESS_LOCAL_READBACK/);
        reject('lease-drifts-after-signing',()=>bind(challenge=>{
            const packet=response(challenge);
            lease.activeSha256='0'.repeat(64);
            return packet;
        })(ticket),/DECAM_WINDOW_WITNESS_LEASE_DRIFT/);
        let clock=Date.now();
        reject('proof-arrives-after-deadline',()=>bind(challenge=>{
            const packet=response(challenge,{now:()=>clock,verifyWin32:()=>true});
            clock=challenge.expiresMs;
            return packet;
        },{now:()=>clock})(ticket),/DECAM_WINDOW_WITNESS_PROOF_SCOPE/);
        assert(fs.readFileSync(current).equals(before));
        assert(!fs.existsSync(active));
        console.log(JSON.stringify({cases,actualInteractiveSession:facts.session,actualWin32HwndReadback:true,
            ephemeralObserverKey:true,simulatedR4Binding:true,serviceSessionQualified:false,
            canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
    } finally {
        clearTimeout(timer);
        if(processWitness.exitCode===null&&processWitness.signalCode===null) processWitness.kill();
        await done;
    }
}

main().catch(error=>{console.error(error);process.exitCode=1;});
