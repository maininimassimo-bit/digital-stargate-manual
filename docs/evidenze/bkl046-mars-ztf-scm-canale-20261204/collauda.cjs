'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const authorityPath=path.join(__dirname,'autorita.cjs');
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(authorityPath)).digest('hex'),
    '9cab4ebdbf2460379e88d7bf26f3076279246e528b99a676885a11286a0c1caf');
const {openAuthority}=require(authorityPath);
const issuerPath=path.join(__dirname,'firmatario.cjs');
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(issuerPath)).digest('hex'),
    '96c1e2f8b88c2eed4f4a4e591a62949c09b2c6c532a6b5351334e4c37f969dfe');
const {makeIssuer}=require(issuerPath);
const {bindCustodiedSigner}=require('./custodia.cjs');
const custodyPath='O:/BKL046-MARS-PJSR-chiave-servizio-v370/chiave.cjs';
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(custodyPath)).digest('hex'),
    '04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5');
const {bindKeyCustody}=require(custodyPath);
const python=process.argv[3],sid=process.argv[4];
const store=path.join(__dirname,'consumo.cjs');
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(store)).digest('hex'),
    'c853cf61dae3cd27fa04de19cfa3e445f0cf0a33d1955a106b4e29edc8677939');
const {bindClaimStore,directoryIdentity}=require(store);
const scratch=fs.mkdtempSync('O:/BKL046-autorita-decam-fixture-');
const operation='BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC';
const host='DSG-SHARED';
const slot=1;
const h=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const canonical=value=>Array.isArray(value)?'['+value.map(canonical).join(',')+']':value&&typeof value==='object'?
    '{'+Object.keys(value).sort().map(k=>JSON.stringify(k)+':'+canonical(value[k])).join(',')+'}':JSON.stringify(value);
const raw=value=>Buffer.from(canonical(value));
const roles=['arb','rq','deployment','operator'];
const keys=Object.fromEntries(roles.map(role=>[role,crypto.generateKeyPairSync('ed25519')]));
const pub=key=>key.publicKey.export({format:'der',type:'spki'}).toString('base64');
const signer=(body,key)=>raw({body,signature:crypto.sign(null,raw(body),keys[key].privateKey).toString('base64')});
const trust=Object.fromEntries(roles.map(role=>[role,pub(keys[role])]));
const trustRaw=raw({schema:'ZTF_SCIENCE_ROLE_TRUST_V1',...trust});
const program={launcherSha256:h(fs.readFileSync(process.argv[2])),
    pixInsightSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
    r4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    descriptorSha256:'4cbb288ec7fd82641ba0ddad7d8482d89255f62feff4400ceb112f9b23a4cd71',slot,evidenceSha256:'8097338363ea090877efb3e14986228e291e49f2baacbae72120e331464b1ca9'};
const subjectRaw=raw({schema:'ZTF_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1',operation,host,launcherComplete:true,...program});
const subjectSha256=h(subjectRaw);
const review={schema:'ZTF_SCIENCE_REVIEW_V1',operation,decision:'APPROVED',subjectSha256};
const arbRaw=signer({...review,role:'ARB'},'arb');
const rqRaw=signer({...review,role:'RQ',arbSha256:h(arbRaw)},'rq');
const nonces=()=>crypto.randomBytes(16).toString('hex');
function fixture(){
    const directory=fs.mkdtempSync(path.join(scratch,'claim-'));
    const reservation=crypto.randomUUID();
    const claimStore=bindClaimStore(directory,directoryIdentity(directory));
    const sessionNonce=nonces();
    const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+60000};
    const enrollmentRaw=signer({schema:'ZTF_SCIENCE_NATIVE_ENROLLMENT_V1',operation,host,subjectSha256,
        arbSha256:h(arbRaw),rqSha256:h(rqRaw),...program,...time,sessionNonce,operatorPublic:trust.operator},'deployment');
    const ownerRaw=signer({schema:'ZTF_SCIENCE_OPERATOR_GRANT_V1',enrollmentSha256:h(enrollmentRaw),operation,sessionNonce,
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
    const permit=body=>signer({schema:'ZTF_SCIENCE_ACTION_PERMIT_V1',...body,sessionNonce,operatorGrantSha256:h(ownerRaw),...time},'operator');
    const original={pid:close.pid,hwnd:close.hwnd,creationFiletime:close.creationFiletime,session:2,originalHandleVerified:true};
    const terminal={receiptSha256:close.terminalSha256,descriptorSha256:close.descriptorSha256,
        bindingSha256:close.bindingSha256,operation,reservation,request:close.request,nonce:close.nonce,slot,session:2,
        readbackVerified:true,receiptReadSha256:h("fixture read"),continuationStartSha256:h("fixture consent"),
        outcome:"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"};
    let exitVerified=true;
    return {start,close,permit,row,inputs,directory,original,terminal,sessionNonce,ownerRaw,enrollmentRaw};
}
const states=[];
const operatorPublicKeySha256=h(keys.operator.publicKey.export({format:'der',type:'spki'}));
const custody=bindKeyCustody({python,sid,publicKeySha256:operatorPublicKeySha256});
const blob=custody.seal(keys.operator.privateKey);

function setup(){
    const f=fixture();
    const authority=openAuthority(f.inputs);
    authority.acquire();
    const capture=JSON.parse(fs.readFileSync(path.join(f.directory,f.sessionNonce+'.json')));
    delete capture.schema;
    const directory=path.join(f.directory,'signed');
    fs.mkdirSync(directory);
    const actionStore=bindClaimStore(directory,directoryIdentity(directory));
    let observedBlob=blob;
    let signCount=0,onSign=null;
    const config={bindKeyCustody,python,sid,operatorPublicKeySha256,sealedBlobSha256:h(blob),
                  readSealedBlob:()=>observedBlob,expectedEnrollmentNonce:f.sessionNonce,
                  expectedOperatorGrantSha256:h(f.ownerRaw)};
    const sign=bindCustodiedSigner(config);
    const options={chain:f.inputs,readClaim:()=>capture,readReservation:()=>({...f.row}),
        readPreparedStart:()=>({reservation:f.row.reservation,originalParentPid:f.row.originalParentPid,
                                entrySha256:f.start.entrySha256,bindingSha256:f.start.bindingSha256}),
        readCloseTarget:()=>({...f.close,originalParentPid:f.row.originalParentPid,originalHandleVerified:true,
                              startPermitConsumed:true}),
        readTerminal:()=>({...f.terminal}),
        actionStore,signCustodied(raw){
            signCount++;
            const result=sign(raw);
            if(onSign!==null)onSign();
            return result;
        } };
    return {f,authority,issuer:makeIssuer(options),config,signCount:()=>signCount,
            replaceBlob:value=>{observedBlob=value;},onSignature:callback=>{onSign=callback;}};
}

const {spawn}=require("node:child_process");
const readline=require("node:readline");
const transportPath=process.argv[5];
const fixturePath=path.join(__dirname,"estremi.py");
const prefix=String.raw`\\.\pipe\DSG-MARS-PJSR-1719-Broker-fixture-`;

function child(role,name){
    const proc=spawn(python,["-I","-S","-B",fixturePath,transportPath,__dirname,role,name,sid],
        {windowsHide:true,stdio:["pipe","pipe","pipe"]});
    let errors="";
    proc.stdin.on("error",()=>{});
    proc.stderr.on("data",chunk=>errors+=chunk);
    const done=new Promise((resolve,reject)=>{
        proc.once("error",reject);
        proc.once("close",code=>code===0?resolve():reject(Error("Fixture process exit "+code+" "+errors)));
    });
    done.catch(()=>{});
    const lines=readline.createInterface({input:proc.stdout})[Symbol.asyncIterator]();
    return {pid:proc.pid,receive:async()=>{
        const line=await lines.next();
        if(line.done){await done;throw Error("Fixture stream closed");}
        return JSON.parse(line.value);
    },send:value=>proc.stdin.write(JSON.stringify(value)+"\n"),stop:async()=>{
        proc.stdin.end();
        const timer=setTimeout(()=>proc.kill(),1500);
        try{await done;}finally{clearTimeout(timer);}
    }};
}

async function serve(mode){
    const {f,authority,issuer,signCount}=setup();
    const name=prefix+nonces(),nextName=prefix+nonces();
    const server=child("server",name);
    const client=child("client",name);
    const request=(permit,enrollmentNonce=f.sessionNonce)=>raw({schema:"BKL046_ZTF_SERVICE_PERMIT_REQUEST_V1",
        enrollmentNonce,permit}).toString("base64");
    try{
        assert.deepEqual(await server.receive(),{status:"READY",phase:0});
        server.send({pid:client.pid,reservation:f.row.reservation,nonce:f.sessionNonce,nextName,
            acceptOriginal:mode!=="foreignPeer",earlyClient:mode==="earlyConnect"});
        client.send({pid:server.pid,bytes:request(mode==="wrongPhase"?f.close:f.start,
            mode==="foreignEnrollment"?"0".repeat(32):f.sessionNonce)});
        const initial=await server.receive();
        if(["foreignPeer","wrongPhase","foreignEnrollment"].includes(mode)){
            const wanted={foreignPeer:"PJSR_BROKER_PIPE_CLIENT_REJECTED",wrongPhase:"ZTF_SVC_REQUEST_PHASE",
                          foreignEnrollment:"ZTF_SVC_REQUEST_SCOPE"};
            assert.equal(initial.reason,wanted[mode]);
            assert.equal(signCount(),0);
            assert.equal((await client.receive()).status,"RETAINED");
            return {permits:0,phases:0};
        }
        assert.equal(initial.status,"SIGN",JSON.stringify({mode,initial}));
        assert.deepEqual(initial.request,f.start);
        server.send({bytes:issuer(initial.request).toString("base64"),stillAdmitted:mode!=="lostAdmission"});
        if(mode==="lostAdmission"){
            assert.equal((await server.receive()).reason,"ZTF_SVC_PEER_LOST_DURING_SIGN");
            assert.equal((await client.receive()).status,"RETAINED");
            assert.equal(signCount(),1);
            return {permits:0,phases:0};
        }
        const startReply=await client.receive();
        assert.equal(startReply.status,"REPLY");
        if(mode==="lostAck"){
            client.send({verified:false});
            assert.equal((await client.receive()).status,"RETAINED");
            assert.equal((await server.receive()).status,"RETAINED");
            assert.equal(signCount(),1);
            return {permits:0,phases:0};
        }
        const startProof=authority.start(f.start,Buffer.from(startReply.bytes,"base64"));
        assert(authority.consumeStart(startProof,f.start));
        client.send({verified:true});
        assert.equal((await client.receive()).status,"ACKNOWLEDGED");
        assert.deepEqual(await server.receive(),{status:"COMPLETE",action:"START_NATIVE"});
        assert.deepEqual(await server.receive(),{status:"READY",phase:1});
        client.send({pid:server.pid,name:nextName,bytes:request(f.close)});
        const closing=await server.receive();
        assert.equal(closing.status,"SIGN");
        assert.deepEqual(closing.request,f.close);
        server.send({bytes:issuer(closing.request).toString("base64")});
        const closeReply=await client.receive();
        assert.equal(closeReply.status,"REPLY");
        const closeProof=authority.close(f.close,Buffer.from(closeReply.bytes,"base64"));
        assert(authority.consumeClose(closeProof,f.close));
        client.send({verified:true});
        assert.equal((await client.receive()).status,"ACKNOWLEDGED");
        assert.deepEqual(await server.receive(),{status:"COMPLETE",action:"CLOSE_NATURAL"});
        assert.equal(signCount(),2);
        client.send({complete:true});
        return {permits:2,phases:2};
    }finally{
        await Promise.all([server.stop(),client.stop()]);
    }
}
async function run(){
    try{
        const results={};
        for(const mode of ["success","earlyConnect","foreignPeer","wrongPhase","foreignEnrollment","lostAdmission","lostAck"])
            results[mode]=await serve(mode);
        console.log(JSON.stringify({results,fixtureWindowsProcesses:true,kernelPeerIdentity:true,dpapiCurrentUser:true,
            serviceAccountTested:false,canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
    }finally{
        blob.fill(0);
        fs.rmSync(scratch,{recursive:true});
    }
}
run().catch(error=>{console.error(error.stack);process.exitCode=1;});
