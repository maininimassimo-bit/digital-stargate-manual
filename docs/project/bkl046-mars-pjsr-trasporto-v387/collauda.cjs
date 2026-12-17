'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const readline=require('node:readline');
const Module=require('node:module');
const {spawn}=require('node:child_process');
const {bindTransport}=require('./trasporto.cjs');
const {makeBroker,bindRemoteClaim}=require('./broker.cjs');
const {acceptPacket}=require('../BKL046-MARS-PJSR-claim-broker-v383/broker_worker.cjs');
const root=path.dirname(__dirname);
const source=path.join(root,'BKL046-MARS-PJSR-autorita-terminale-v378','collauda.cjs');
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const raw=fs.readFileSync(source);
assert.equal(hash(raw),'0e404e681338e80fe63954e80e18f16be162595bb1aa3fdf2cc3f1aed0a6430e');
const fixture=new Module(source,module);
fixture.filename=source;
fixture._compile(raw.toString('utf8').split('const tests=[];')[0]+'\nmodule.exports={setup,openAuthority};',source);
const {setup,openAuthority}=fixture.exports;
const python=process.argv[2], sid=process.argv[3];
const registry='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json';
const before=fs.readFileSync(registry);

function openServer(endpoint){
    const fixturePath=path.join(__dirname,'fixture-server.py');
    const child=spawn(python,['-I','-S','-B',fixturePath,'server',endpoint,sid],
        {stdio:['pipe','pipe','pipe'],shell:false,windowsHide:true});
    child.stdin.on('error',()=>{});
    child.stderr.resume();
    const lines=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
    const done=new Promise(resolve=>{
        child.once('error',()=>resolve({code:null}));
        child.once('close',(code,signal)=>resolve({code,signal}));
    });
    function send(value){child.stdin.write(JSON.stringify(value)+'\n');}
    async function read(){
        let timer;
        try{
            const row=await Promise.race([lines.next(),new Promise((_,reject)=>{
                timer=setTimeout(()=>reject(Error('TEST_BROKER_TIMEOUT')),9500);
            })]);
            assert(!row.done);
            return JSON.parse(row.value);
        }finally{clearTimeout(timer);}
    }
    return {child,done,send,read};
}

async function scenario(mode){
    const material=setup();
    const pair=crypto.generateKeyPairSync('ed25519'), publicDer=pair.publicKey.export({type:'spki',format:'der'});
    const brokerPublicSha256=hash(publicDer);
    let consumed=0;
    const broker=makeBroker({authorityConfig:material.config,readLease:()=>null,
        consumeMarker:sessionNonce=>{consumed++;return {sessionNonce,markerIdentity:'1:2:3'};},
        privateKey:pair.privateKey,brokerPublicSha256});
    const endpoint='\\\\.\\pipe\\DSG-MARS-PJSR-1719-Broker-fixture-'+crypto.randomBytes(16).toString('hex');
    const svc=openServer(endpoint);
    try {
        assert.equal((await svc.read()).status,'READY');
        let seen=0;
        const exchange=bindTransport({python,endpoint,fixture:true,observeServer:()=>{
            seen++;
            return {pid:mode==='wrongServerPid'?svc.child.pid+1:svc.child.pid,
                identity:mode==='serverIdentityDrift'&&seen>1?'drift':'fixture'};
        }});
        const client=bindRemoteClaim({exchange,publicDer,brokerPublicSha256,
            enrollmentSha256:hash(material.config.enrollmentRaw),subjectSha256:material.config.subjectSha256});
        const permit=material.sign(material.acquire);
        // The server fixture uses the PID reported by the kernel on the live pipe.
        const task=client.prepare(material.acquire,permit).then(()=>null,err=>err);
        svc.send({clientPid:null});
        const req=await svc.read();
        if(mode==='wrongServerPid'){
            assert.equal(req.status,'RETAINED');
            assert.match((await task).message,/WIRE_RESPONSE/);
            assert.equal(consumed,0);
        }else{
            assert.equal(req.status,'REQUEST');
            const packet=acceptPacket(Buffer.from(req.raw,'base64'),req.clientPid);
            assert.notEqual(req.clientPid,process.pid);
            let receipt=broker(packet);
            if(mode==='alteredReceipt')receipt[receipt.length-3]^=1;
            svc.send({raw:receipt.toString('base64')});
            const result=await task;
            if(mode==='valid'){
                assert.equal(result,null);
                const authority=openAuthority({...material.config,claimStore:client});
                assert.deepEqual(authority.consume(material.acquire,permit).request,material.acquire);
                assert.equal((await svc.read()).status,'ACKNOWLEDGED');
            }else{
                assert(result instanceof Error);
                assert.equal((await svc.read()).status,'RETAINED');
            }
            assert.equal(consumed,1);
        }
        const ended=await svc.done;
        assert.equal(ended.code,mode==='valid'?0:13);
        return {mode,receiptAccepted:mode==='valid',acknowledged:mode==='valid',brokerCalls:consumed};
    }finally{
        svc.child.stdin.end();
        if(svc.child.exitCode===null&&svc.child.signalCode===null)svc.child.kill();
    }
}

(async()=>{
    const cases=[];
    for(const mode of ['valid','wrongServerPid','serverIdentityDrift','alteredReceipt'])cases.push(await scenario(mode));
    assert(fs.readFileSync(registry).equals(before));
    const report={cases,actualKernelPipe:true,actualEd25519:true,fixtureBrokerProcess:true,
                  serviceRegistered:false,canonicalUnchanged:true,pixInsightStarted:false};
    fs.writeFileSync(process.argv[4],JSON.stringify(report,null,2)+'\n',{flag:'wx',flush:true});
    console.log(JSON.stringify(report));
})().catch(err=>{process.stderr.write(String(err.stack));process.exitCode=1;});