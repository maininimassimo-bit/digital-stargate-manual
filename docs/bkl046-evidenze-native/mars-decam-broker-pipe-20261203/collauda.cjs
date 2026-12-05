'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {openAuthority}=require('O:/BKL046-MARS-DECam-firmatario-20261203/autorita.cjs');
const {makeIssuer}=require('O:/BKL046-MARS-DECam-firmatario-20261203/firmatario.cjs');
const store='O:/BKL046-MARS-DECam-Gaia-autorita-v1/consumo.cjs';
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(store)).digest('hex'),
    '1285ec087137ab29f768c138020b803f8d5435bb7c3ef2c0e4d5180664a97432');
const {bindClaimStore,directoryIdentity}=require(store);
const scratch=fs.mkdtempSync('O:/BKL046-autorita-decam-fixture-');
const operation='BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001';
const host='DSG-SHARED';
const slot=221;
const h=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const canonical=value=>Array.isArray(value)?'['+value.map(canonical).join(',')+']':value&&typeof value==='object'?
    '{'+Object.keys(value).sort().map(k=>JSON.stringify(k)+':'+canonical(value[k])).join(',')+'}':JSON.stringify(value);
const raw=value=>Buffer.from(canonical(value));
const roles=['arb','rq','deployment','operator'];
const keys=Object.fromEntries(roles.map(role=>[role,crypto.generateKeyPairSync('ed25519')]));
const pub=key=>key.publicKey.export({format:'der',type:'spki'}).toString('base64');
const signer=(body,key)=>raw({body,signature:crypto.sign(null,raw(body),keys[key].privateKey).toString('base64')});
const trust=Object.fromEntries(roles.map(role=>[role,pub(keys[role])]));
const trustRaw=raw({schema:'DECAM_SCIENCE_ROLE_TRUST_V1',...trust});
const program={launcherSha256:h(fs.readFileSync(process.argv[2])),
    pixInsightSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
    r4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    descriptorSha256:'87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32',slot,evidenceSha256:'66a883bd13a044554da1c65fde38009558797ae2c5696c31dff9693c15fc752d'};
const subjectRaw=raw({schema:'DECAM_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1',operation,host,launcherComplete:true,...program});
const subjectSha256=h(subjectRaw);
const review={schema:'DECAM_SCIENCE_REVIEW_V1',operation,decision:'APPROVED',subjectSha256};
const arbRaw=signer({...review,role:'ARB'},'arb');
const rqRaw=signer({...review,role:'RQ',arbSha256:h(arbRaw)},'rq');
const nonces=()=>crypto.randomBytes(16).toString('hex');
function fixture(){
    const directory=fs.mkdtempSync(path.join(scratch,'claim-'));
    const reservation=crypto.randomUUID();
    const claimStore=bindClaimStore(directory,directoryIdentity(directory));
    const sessionNonce=nonces();
    const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+60000};
    const enrollmentRaw=signer({schema:'DECAM_SCIENCE_NATIVE_ENROLLMENT_V1',operation,host,subjectSha256,
        arbSha256:h(arbRaw),rqSha256:h(rqRaw),...program,...time,sessionNonce,operatorPublic:trust.operator},'deployment');
    const ownerRaw=signer({schema:'DECAM_SCIENCE_OPERATOR_GRANT_V1',enrollmentSha256:h(enrollmentRaw),operation,sessionNonce,
        actions:['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE'],maxStarts:1,...time},'operator');
    const row={operation,reservation,originalParentPid:421,session:2,activeSha256:'a'.repeat(64),originalSha256:'b'.repeat(64)};
    const inputs={trustRaw,trustSha256:h(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
        readReservation:()=>({...row}),claimStore,readOriginal:()=>({...original}),readTerminal:()=>({...terminal}),
        verifyExit:()=>exitVerified,installedEvidenceSha256:program.evidenceSha256,installedLauncherSha256:program.launcherSha256,
        installedPixInsightSha256:program.pixInsightSha256,installedR4ManifestSha256:program.r4ManifestSha256};
    const start={action:'START_NATIVE',operation,reservation,session:2,slot,bindingSha256:'c'.repeat(64),entrySha256:'d'.repeat(64)};
    const close={action:'CLOSE_NATURAL',operation,reservation,slot,bindingSha256:start.bindingSha256,
        descriptorSha256:program.descriptorSha256,pid:522,hwnd:7133,creationFiletime:'134400010000000000',
        request:'test-request',nonce:nonces(),session:2,terminalSha256:'e'.repeat(64),frameSha256:'f'.repeat(64)};
    const permit=body=>signer({schema:'DECAM_SCIENCE_ACTION_PERMIT_V1',...body,sessionNonce,operatorGrantSha256:h(ownerRaw),...time},'operator');
    const original={pid:close.pid,hwnd:close.hwnd,creationFiletime:close.creationFiletime,session:2,originalHandleVerified:true};
    const terminal={receiptSha256:close.terminalSha256,descriptorSha256:close.descriptorSha256,
        bindingSha256:close.bindingSha256,operation,reservation,request:close.request,nonce:close.nonce,slot,session:2};
    let exitVerified=true;
    return {start,close,permit,row,inputs,directory,original,terminal,sessionNonce,ownerRaw,enrollmentRaw};
}
const cases=[];
function setup(){
    const f=fixture();
    const authority=openAuthority(f.inputs);
    authority.acquire();
    const claimFile=path.join(f.directory,f.sessionNonce+'.json');
    const captured=JSON.parse(fs.readFileSync(claimFile));
    delete captured.schema;
    const directory=path.join(f.directory,'signed');
    fs.mkdirSync(directory);
    const actionStore=bindClaimStore(directory,directoryIdentity(directory));
    let signCount=0;
    const observations={
        claim:captured,
        prepared:{reservation:f.row.reservation,originalParentPid:f.row.originalParentPid,
                  entrySha256:f.start.entrySha256,bindingSha256:f.start.bindingSha256},
        close:{...f.close,originalParentPid:f.row.originalParentPid,originalHandleVerified:true,startPermitConsumed:false},
    };
    const options={chain:f.inputs,readClaim:()=>observations.claim,readReservation:()=>({...f.row}),
        readPreparedStart:()=>observations.prepared,readCloseTarget:()=>observations.close,actionStore,
        signCustodied(raw){
            signCount++;
            return crypto.sign(null,raw,keys.operator.privateKey);
        },
    };
    return {f,authority,observations,options,issuer:makeIssuer(options),signCount:()=>signCount};
}

const readline=require('node:readline');
const {spawn}=require('node:child_process');
const python=process.argv[3],sid=process.argv[4];
const state='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json';
const before=fs.readFileSync(state);

function start(role,endpoint){
    const child=spawn(python,['-I','-S','-B',path.join(__dirname,'fixture.py'),role,endpoint,sid],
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
                timer=setTimeout(()=>reject(Error('DECAM_FIXTURE_PIPE_READ_TIMEOUT')),12000);
            })]);
            assert(!row.done,details);
            return JSON.parse(row.value);
        }finally{clearTimeout(timer);}
    }
    return {child,done,send,read};
}

async function trial(mode){
    const s=setup();
    const endpoint='\\\\.\\pipe\\DSG-MARS-DECAM-Science-v1-fixture-'+nonces();
    const server=start('server',endpoint),client=start('client',endpoint);
    try{
        const [serverIdentification,operatorIdentification]=await Promise.all([server.read(),client.read()]);
        assert.equal(serverIdentification.status,'IDENTITY');
        assert.equal(operatorIdentification.status,'IDENTITY');
        const broker=serverIdentification.facts,operator=operatorIdentification.facts;
        assert.equal(broker.pid,server.child.pid);assert.equal(operator.pid,client.child.pid);
        const entire={broker,operator,reservation:s.f.row.reservation,expiresMs:Date.now()+15000,
                      requests:{START_NATIVE:s.f.start,CLOSE_NATURAL:s.f.close}};
        server.send(mode==='bad-client-clock'?{...entire,operator:{...operator,creationFiletime:'1'}}:entire);
        client.send(mode==='bad-server-clock'?{...entire,broker:{...broker,creationFiletime:'1'}}:entire);
        if(mode==='bad-client-clock'||mode==='bad-server-clock'){
            const wrong=mode==='bad-client-clock'?server:client;
            const result=await wrong.read();
            assert.equal(result.status,'RETAINED');assert.match(result.reason,/DECAM_BROKER_ORIGINAL_PROCESS/);
            assert.equal((await wrong.done).code,13);assert.equal(s.signCount(),0);
            return {mode,signed:0,acknowledged:0};
        }
        let acknowledged=0;
        for(const [index,action] of ['START_NATIVE','CLOSE_NATURAL'].entries()){
            assert.deepEqual(await server.read(),{status:'READY',action});
            assert.deepEqual(await client.read(),{status:'AWAIT',action});
            if(mode==='wrong-action'&&index===0){
                client.send({ready:true,override:s.f.close});
                const blocked=await client.read();
                assert.equal(blocked.status,'RETAINED');assert.match(blocked.reason,/DECAM_BROKER_REQUEST_SCOPE/);
                assert.equal((await client.done).code,13);assert.equal(s.signCount(),0);
                return {mode,signed:0,acknowledged:0};
            }
            client.send({ready:true});
            const request=await server.read();
            assert.equal(request.status,'REQUEST');assert.equal(request.clientPid,operator.pid);
            const expected=index===0?s.f.start:s.f.close;
            assert.deepEqual(request.request,expected);
            const value=s.issuer(request.request);
            const response=JSON.parse(value);
            if(mode==='modified-signature'&&index===0) response.body.entrySha256='0'.repeat(64);
            server.send({signed:Buffer.from(canonical(response)).toString('base64')});
            const received=await client.read();
            assert.equal(received.status,'REPLY');assert.deepEqual(received.request,expected);
            const bytes=Buffer.from(received.raw,'base64');
            if(mode==='modified-signature'){
                assert.throws(()=>s.authority.start(received.request,bytes),/MARS_AUTH_SIGNATURE/);
                client.send({accepted:false});
                assert.equal((await client.read()).status,'RETAINED');
                assert.equal((await server.read()).status,'RETAINED');
                assert.equal((await client.done).code,13);assert.equal((await server.done).code,13);
                assert.equal(s.signCount(),1);
                return {mode,signed:1,acknowledged:0};
            }
            if(index===0){
                const permit=s.authority.start(received.request,bytes);
                assert(s.authority.consumeStart(permit,received.request));
                s.observations.close.startPermitConsumed=true;
            }else{
                const permit=s.authority.close(received.request,bytes);
                assert(s.authority.consumeClose(permit,received.request));
            }
            client.send({accepted:true});acknowledged++;
        }
        assert.equal((await client.read()).status,'DONE');assert.equal((await server.read()).status,'DONE');
        assert.equal((await client.done).code,0);assert.equal((await server.done).code,0);
        return {mode,signed:s.signCount(),acknowledged};
    }finally{
        for(const endpoint of [server,client]){
            endpoint.child.stdin.end();
            if(endpoint.child.exitCode===null&&endpoint.child.signalCode===null) endpoint.child.kill();
            await endpoint.done;
        }
    }
}

(async()=>{
    try{
        for(const mode of ['valid','bad-client-clock','bad-server-clock','wrong-action','modified-signature'])
            cases.push(await trial(mode));
        assert.deepEqual(fs.readFileSync(state),before);
        console.log(JSON.stringify({cases,rawWin32NamedPipe:true,peerPidAndFiletimeChecked:true,
            separateEndpointProcesses:true,actualSignerAndVerifier:true,ephemeralEd25519Keys:true,
            restrictedServiceAccountTested:false,canonicalAdmissionRequested:false,pixInsightStarted:false}));
    }finally{
        for(const entry of fs.readdirSync(scratch)) {
            const directory=path.join(scratch,entry);
            for(const leaf of fs.readdirSync(directory)) {
                const item=path.join(directory,leaf);
                if(fs.lstatSync(item).isDirectory()) {
                    for(const child of fs.readdirSync(item)) fs.unlinkSync(path.join(item,child));
                    fs.rmdirSync(item);
                } else fs.unlinkSync(item);
            }
            fs.rmdirSync(directory);
        }
        fs.rmdirSync(scratch);
    }
})().catch(err=>{console.error(err);process.exitCode=1;});