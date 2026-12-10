'use strict';

const assert=require('node:assert/strict');
const path=require('node:path');
const crypto=require('node:crypto');
const {spawn,spawnSync}=require('node:child_process');
const {createInterface}=require('node:readline');
const {parkFixtureObserver}=require('./osservatore.cjs');
const {bindChallengeFactory,respondWindowChallenge}=require(
    '../BKL046-MARS-DECam-Canale-Osservatore-V3-20261210/osservatore.cjs');
const [python,sid]=process.argv.slice(2);
const digest=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const pyPin='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const identityPath='O:/BKL046-MARS-roundtrip-padre-figlio-v1/identita.py';
const command=[
    'import json, os, runpy, sys',
    'code=runpy.run_path(sys.argv[1])',
    'with code["LiveProcess"](os.getppid()) as parent: print(json.dumps(parent.observe()))',
].join('\n');
const actual=spawnSync(python,['-I','-S','-B','-c',command,identityPath],{windowsHide:true,timeout:4000});
assert.equal(actual.status,0);
const {readFileSync}=require('node:fs');
const facts=JSON.parse(actual.stdout);
const parent={facts,imageSha256:digest(readFileSync(facts.exe))};

async function main(){
    const pair=crypto.generateKeyPairSync('ed25519');
    const der=pair.publicKey.export({format:'der',type:'spki'});
    const trustRaw=Buffer.from(JSON.stringify({observer:der.toString('base64')}));
    const subjectRaw=Buffer.from(JSON.stringify({observerKeySha256:digest(der)}));
    const subjectSha256=digest(subjectRaw);
    const claim={sessionNonce:crypto.randomBytes(16).toString('hex')};
    const scope={operation:'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',reservation:crypto.randomUUID(),
        session:facts.session,originalParentPid:facts.pid};
    const lease={...scope,currentSha256:'2'.repeat(64),activeSha256:'3'.repeat(64),
        originalSha256:'4'.repeat(64),originalParentFiletime:facts.creationFiletime};
    const ticket={...scope,pid:process.pid+200,hwnd:10,creationFiletime:facts.creationFiletime,
        imageSha256:pyPin,bindingSha256:'5'.repeat(64),terminalSha256:'6'.repeat(64),
        frameSha256:'7'.repeat(64),request:'fixture-orion',nonce:'8'.repeat(32)};
    const prepare=bindChallengeFactory({subjectSha256,observerPublicKey:pair.publicKey,
        observerKeySha256:digest(der),readLease:()=>lease});
    let reads=0,signs=0;
    const expiresAtMs=Date.now()+25000;
    const observer=await parkFixtureObserver({parent,scope,claim,expiresAtMs,observerSid:sid,responder:{
        scope(){reads++;return prepare(ticket).challenge.scope;},
        respond(challenge){
            signs++;
            return respondWindowChallenge(challenge,{subjectSha256,readLease:()=>lease,readExpectedWindow:()=>ticket,
                verifyWin32:()=>true,sign:raw=>crypto.sign(null,raw,pair.privateKey)});
        }
    }});
    const fixture=path.join(__dirname,'fixture.py');
    const endpoint='\\\\.\\pipe\\DSG-MARS-DECAM-Observer-v3-fixture-'+claim.sessionNonce;
    const service=spawn(python,['-I','-S','-B',fixture,'service',endpoint,sid],
        {windowsHide:true,stdio:['pipe','pipe','inherit']});
    const lines=createInterface({input:service.stdout});
    const iter=lines[Symbol.asyncIterator]();
    const done=new Promise(resolve=>service.once('close',resolve));
    const timer=setTimeout(()=>{service.kill();observer.close();},20000);
    async function read(status){
        const row=await iter.next();
        assert(!row.done);
        const value=JSON.parse(row.value);
        assert.equal(value.status,status,value.reason);
        return value;
    }
    function send(value){service.stdin.write(JSON.stringify(value)+'\n');}
    try{
        const id=await read('IDENTITY');
        assert(BigInt(id.facts.creationFiletime)>BigInt(observer.identity.facts.creationFiletime));
        const serviceId={facts:id.facts,imageSha256:pyPin};
        await assert.rejects(observer.bindService(serviceId,{pid:service.pid+1,scmImagePathSha256:null}),
            /DECAM_PARK_OBSERVER_BIND/);
        const receipt={pid:service.pid,scmImagePathSha256:null};
        await observer.bindService(serviceId,receipt);
        await assert.rejects(observer.bindService(serviceId,receipt),/DECAM_PARK_OBSERVER_BIND/);
        assert.equal(reads,0);
        const own=prepare(ticket).challenge.scope;
        send({observer:observer.identity,service:serviceId,scope:own,enrollment_nonce:claim.sessionNonce,
            enrollment_expires:expiresAtMs,fixture:{lease,ticket,chain:{trustRaw:trustRaw.toString('base64'),
                trustSha256:digest(trustRaw),subjectRaw:subjectRaw.toString('base64'),subjectSha256}}});
        for(let index=0;index<3;index++){
            const {challenge,verify}=prepare(ticket);
            send({challenge});
            const packet=await read('ACKNOWLEDGED');
            assert.equal(packet.index,index);
            assert(verify(Buffer.from(packet.packet,'base64')));
        }
        await read('DONE');
        assert.equal(await done,0);
        assert.deepEqual(await observer.exited,{code:0,signal:null});
        assert.equal(reads,6);
        assert.equal(signs,3);
        console.log(JSON.stringify({actualWindowsChildrenAndNamedPipe:true,observerParkedBeforeService:true,
            pipeReadyBeforeWindowReads:true,signedProofsAcknowledged:signs,localReads:reads,wrongPidRefused:true,
            secondBindRefused:true,simulatedWindowAndService:true,serviceSessionZeroQualified:false,
            canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
    }finally{
        clearTimeout(timer);
        lines.close();
        if(service.exitCode===null&&service.signalCode===null)service.kill();
        await Promise.all([done,observer.close()]);
    }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
