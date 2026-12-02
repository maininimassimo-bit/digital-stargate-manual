'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const readline=require('node:readline');
const Module=require('node:module');
const {spawn}=require('node:child_process');
const {acceptPacket}=require('./broker_worker.cjs');

const root=path.dirname(__dirname);
const src=path.join(root,'BKL046-MARS-PJSR-broker-ricevuta-v368','collauda.cjs');
const raw=fs.readFileSync(src);
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
assert.equal(hash(raw),'1f6c4bc130ecc76a5a91c0c320a3b98ce37cae682330538644138b60a6e2e119');
const fixture=new Module(src,module);
fixture.filename=src;
fixture._compile(raw.toString('utf8').split('const checks=[];')[0]+'\nmodule.exports={scenario,claimFromReceipt,opts,payload};',src);
const {scenario,claimFromReceipt,opts,payload}=fixture.exports;
const python=process.argv[2];
const sid=process.argv[3];
const registry=path.join('K:/','DigitalStarGate','pixinsight-coordination-20261114-r1','state','active.json');
const before=fs.readFileSync(registry);

function start(role,endpoint){
    const child=spawn(python,['-I','-S','-B',path.join(__dirname,'fixture-pipe.py'),role,endpoint,sid],
                      {stdio:['pipe','pipe','pipe'],shell:false});
    child.stdin.on('error',()=>{});
    let details='';
    child.stderr.on('data',data=>{details=(details+data.toString()).slice(-8192);});
    const lines=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
    const done=new Promise((resolve,reject)=>{
        child.once('error',reject);child.once('close',(code,signal)=>resolve({code,signal}));
    });
    function send(data){child.stdin.write(JSON.stringify(data)+'\n');}
    async function read(){
        let timer;
        try{
            const row=await Promise.race([lines.next(),new Promise((_,reject)=>{
                timer=setTimeout(()=>reject(Error('FIXTURE_PIPE_READ_TIMEOUT')),10000);
            })]);
            assert(!row.done,details);
            return JSON.parse(row.value);
        }finally{clearTimeout(timer);}
    }
    return {child,done,send,read};
}

async function trial(mode) {
    const {dir,server:make,packet,claim}=scenario();
    const message=packet();
    const endpoint='\\\\.\\pipe\\DSG-MARS-PJSR-1719-Broker-fixture-'+crypto.randomBytes(16).toString('hex');
    let reqRaw;
    const server=start('server',endpoint);
    let client;
    try {
        assert.equal((await server.read()).status,'READY');
        client=start('client',endpoint);
        reqRaw=payload({request:message.request,permit:message.permitRaw.toString('base64'),
                        challenge:message.challenge,operatorPid:client.child.pid+(mode==='forgedPacketPid'?1:0)});
        server.send({clientPid:client.child.pid+(mode==='wrongClientPid'?1:0)});
        client.send({raw:reqRaw.toString('base64'),serverPid:server.child.pid+(mode==='wrongServerPid'?1:0)});
        const request=await server.read();
        if(mode==='wrongClientPid'||mode==='wrongServerPid'){
            assert.equal(request.status,'RETAINED');
            const failure=await client.read();
            assert.equal(failure.status,'RETAINED');
            assert.equal((await server.done).code,13);
            assert.equal((await client.done).code,13);
            assert.equal(fs.readdirSync(dir).length,0);
            return {mode,accepted:false,ledgerConsumed:false};
        }
        assert.equal(request.status,'REQUEST');
        assert.equal(request.clientPid,client.child.pid);
        const exact=Buffer.from(request.raw,'base64');
        assert(exact.equals(reqRaw));
        if(mode==='forgedPacketPid'){
            assert.throws(()=>acceptPacket(exact,request.clientPid),/PJSR_WORKER_PACKET_SCOPE/);
            assert.equal(fs.readdirSync(dir).length,0);
            server.child.stdin.end();
            assert.equal((await server.read()).status,'RETAINED');
            assert.equal((await client.read()).status,'RETAINED');
            assert.equal((await server.done).code,13);
            assert.equal((await client.done).code,13);
            return {mode,accepted:false,ledgerConsumed:false};
        }
        const packet=acceptPacket(exact,request.clientPid);
        assert.throws(()=>acceptPacket(payload({...JSON.parse(exact),request:{action:'RELEASE'}}),request.clientPid),
                      /PJSR_WORKER_PACKET_SCOPE/);
        let receipt=make()(packet);
        if(mode==='alteredReceipt'){
            const wrong=JSON.parse(receipt);
            wrong.body.markerIdentity='1:2:3';
            receipt=payload(wrong);
        }
        server.send({raw:receipt.toString('base64')});
        const answer=await client.read();
        assert.equal(answer.status,'REPLY');
        const receivedReceipt=Buffer.from(answer.raw,'base64');
        if(mode==='valid'){
            const store=claimFromReceipt({receiptRaw:receivedReceipt,challenge:message.challenge,...opts});
            assert.equal(store.claim(claim()).sessionNonce,message.request.nonce);
            client.send({accepted:true});
            assert.equal((await client.read()).status,'VERIFIED');
            assert.equal((await server.read()).status,'ACKNOWLEDGED');
            assert.equal((await server.done).code,0);
            assert.equal((await client.done).code,0);
        }else{
            assert.throws(()=>claimFromReceipt({receiptRaw:receivedReceipt,challenge:message.challenge,...opts}),
                /PJSR_BROKER_RECEIPT_SIGNATURE/);
            client.send({accepted:false});
            assert.equal((await client.read()).status,'RETAINED');
            assert.equal((await server.read()).status,'RETAINED');
            assert.equal((await server.done).code,13);
            assert.equal((await client.done).code,13);
        }
        assert.equal(fs.readdirSync(dir).length,1);
        return {mode,accepted:mode==='valid',ledgerConsumed:true};
    }finally{
        server.child.stdin.end();
        if(client)client.child.stdin.end();
    }
}

(async()=>{
    const cases=[];
    for(const mode of ['valid','wrongServerPid','wrongClientPid','alteredReceipt','forgedPacketPid'])cases.push(await trial(mode));
    assert(fs.readFileSync(registry).equals(before));
    const report={schema:'BKL046_MARS_PJSR_WORKER_WIRE_FIXTURE_V1',cases,actualLocalNamedPipe:true,
         distinctProcessIdentifiers:true,restrictedRemoteFlag:true,remoteConnectionTested:false,
         brokerServiceIdentitySimulated:true,canonicalUnchanged:true,pixInsightStarted:false};
    const bytes=Buffer.from(JSON.stringify(report,null,2)+'\n');
    fs.writeFileSync(process.argv[4],bytes,{flag:'wx',flush:true});
    console.log(hash(bytes));
})().catch(err=>{process.stderr.write(String(err.stack));process.exitCode=1;});
