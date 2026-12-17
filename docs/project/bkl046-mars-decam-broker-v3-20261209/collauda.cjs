'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {openAuthority}=require('../BKL046-MARS-DECam-Firmatario-V3-20261209/autorita.cjs');
const {bindClaimStore,directoryIdentity}=require('../BKL046-MARS-DECam-Mandato-Differenziale-20261209/consumo.cjs');

const operation='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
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
const trustRaw=raw({schema:'DECAM_ORION_ROLE_TRUST_V1',...trust});
const program={launcherSha256:h(fs.readFileSync(process.argv[2])),
    pixInsightSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
    r4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    descriptorSha256:'44295affa83d40494c39610e7f807b8473bd4cce20658d47eb9d34fb2deee63a',slot,
    currentSha256:'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd',
    evidenceSha256:'9501c2a3fe6090b5942b7ec6d7de555398abf609af764d553a7ff7268a84c35c',
    librarySha256:'bdb18a2c039cf7a8ca95340954db7b9b30d5d47550a80a2758a8f9e03fcafef0',
    profileFragmentSha256:'82b7946636ba3be29ae988c9a6af231d88de3f4bb9e0b997ac6fb10e1b34f499',
    profileContractSha256:'fde318d71a14733c05f6aedaffc0891eeaa0849a4ce73c494409ccd3cf0d4986',
    timeBudgetSha256:h(fs.readFileSync(path.join(__dirname,'..','BKL046-MARS-DECam-Scadenze-Native-20261209','budget.json')))};
const subjectRaw=raw({schema:'DECAM_ORION_NATIVE_LAUNCHER_SUBJECT_V3',operation,host,launcherComplete:true,...program});
const subjectSha256=h(subjectRaw);
const review={schema:'DECAM_ORION_REVIEW_V1',operation,decision:'APPROVED',subjectSha256};
const arbRaw=signer({...review,role:'ARB'},'arb');
const rqRaw=signer({...review,role:'RQ',arbSha256:h(arbRaw)},'rq');
const nonces=()=>crypto.randomBytes(16).toString('hex');
function fixture(directory,readReservation){
    const claimStore=bindClaimStore(directory,directoryIdentity(directory));
    const sessionNonce=nonces();
    const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+170000};
    const enrollmentRaw=signer({schema:'DECAM_ORION_NATIVE_ENROLLMENT_V1',operation,host,subjectSha256,
        arbSha256:h(arbRaw),rqSha256:h(rqRaw),...program,...time,sessionNonce,operatorPublic:trust.operator},'deployment');
    const ownerRaw=signer({schema:'DECAM_ORION_OPERATOR_GRANT_V1',enrollmentSha256:h(enrollmentRaw),operation,sessionNonce,
        actions:['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE'],maxStarts:1,...time},'operator');
    const inputs={trustRaw,trustSha256:h(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
        readReservation,claimStore,readOriginal:()=>null,readTerminal:()=>null,
        verifyExit:()=>false,installedEvidenceSha256:program.evidenceSha256,installedLauncherSha256:program.launcherSha256,
        installedPixInsightSha256:program.pixInsightSha256,installedR4ManifestSha256:program.r4ManifestSha256,
        installedCurrentSha256:program.currentSha256,installedLibrarySha256:program.librarySha256,
        installedProfileFragmentSha256:program.profileFragmentSha256,
        installedProfileContractSha256:program.profileContractSha256,installedTimeBudgetSha256:program.timeBudgetSha256};
    const permit=(body,expiresAtMs=time.expiresAtMs)=>signer({schema:'DECAM_ORION_ACTION_PERMIT_V1',...body,
        sessionNonce,operatorGrantSha256:h(ownerRaw),...time,expiresAtMs},'operator');
    return {permit,inputs,sessionNonce};
}

const {makeIssuer}=require('../BKL046-MARS-DECam-Firmatario-V3-20261209/firmatario.cjs');
const {bindCustodiedSigner}=require('../BKL046-MARS-DECam-Firmatario-V3-20261209/custodia.cjs');
const {observePreparedStart}=require('../BKL046-MARS-DECam-Firmatario-V3-20261209/materiale.cjs');
const custodyFile='O:/BKL046-MARS-PJSR-chiave-servizio-v370/chiave.cjs';
assert.equal(h(fs.readFileSync(custodyFile)),'04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5');
const {bindKeyCustody}=require(custodyFile);
const python=process.argv[3],sid=process.argv[4];
const operatorPublicKeySha256=h(keys.operator.publicKey.export({format:'der',type:'spki'}));
const keyCustody=bindKeyCustody({python,sid,publicKeySha256:operatorPublicKeySha256});
const sealed=keyCustody.seal(keys.operator.privateKey);
const library=fs.readFileSync(path.join(__dirname,'..','BKL046-MARS-DECam-Profilo-Nativo-Differenziale-20261209','finali','libreria.js'));
const fragment=fs.readFileSync(path.join(__dirname,'..','BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203','decam-fragment.xspd'));
assert.equal(h(library),program.librarySha256);
assert.equal(h(fragment),program.profileFragmentSha256);
const scratch=fs.mkdtempSync('O:/decam-pipe-v3-');
const interactiveSession=Number(process.argv[5]);
assert(Number.isSafeInteger(interactiveSession)&&interactiveSession>0);

function setup(){
    const root=fs.mkdtempSync(path.join(scratch,'run-'));
    const row={operation,reservation:crypto.randomUUID(),session:interactiveSession,request:'issuer-witness',nonce:nonces(),
       originalParentPid:421,activeSha256:'a'.repeat(64),originalSha256:'b'.repeat(64),
       currentSha256:program.currentSha256,r4ManifestSha256:program.r4ManifestSha256};
    const directory=path.join(root,row.reservation);
    const claims=path.join(root,'claims');
    const actions=path.join(root,'actions');
    for(const child of [directory,claims,actions])fs.mkdirSync(child);
    const f=fixture(claims,()=>({...row}));
    const pi='C:\\Program Files\\PixInsight\\bin\\PixInsight.exe';
    const temp=path.join('\\\\172.30.246.1\\DSG-K-Work$\\BKL046-archivi-scientifici\\decam-scratch',row.reservation);
    const authorityRow={parentPid:row.originalParentPid,currentSha256:row.currentSha256,
        activeSha256:row.activeSha256,originalSha256:row.originalSha256};
    const manifest={argv:[pi,'--new=221','--automation-mode','--no-startup-check-updates',
                  '--startup-script='+path.join(directory,'decam-orion-startup.js')],cwd:directory,
        authority:authorityRow,tempEnvironment:{TEMP:temp,TMP:temp},librarySha256:program.librarySha256,
        planSha256:program.descriptorSha256,reviewSha256:program.evidenceSha256,
        installedRuntimeSha256:program.pixInsightSha256,profileContractSha256:program.profileContractSha256,
        timeBudgetSha256:program.timeBudgetSha256,profileFragment:{path:path.join(directory,'decam-fragment.xspd'),
            sha256:program.profileFragmentSha256,byteLength:fragment.length}};
    const input={authority:authorityRow,plan:{descriptorSha256:program.descriptorSha256,nonce:row.nonce,
        scope:{operation,reservation:row.reservation,session:row.session,request:row.request}}};
    const manifestRaw=raw(manifest);
    const entry=Buffer.concat([Buffer.from('#engine v8\n'),library,Buffer.from('\nrunDecamDifferentialEntry('),
        raw(input),Buffer.from(');\n')]);
    fs.writeFileSync(path.join(directory,'launch-binding.json'),manifestRaw,{flag:'wx'});
    fs.writeFileSync(path.join(directory,'decam-orion-startup.js'),entry,{flag:'wx'});
    fs.writeFileSync(path.join(directory,'decam-fragment.xspd'),fragment,{flag:'wx'});
    const start={action:'START_NATIVE',operation,reservation:row.reservation,session:row.session,slot,
        bindingSha256:h(manifestRaw),entrySha256:h(entry)};
    const close={action:'CLOSE_NATURAL',operation,reservation:row.reservation,session:row.session,slot,
        bindingSha256:start.bindingSha256,descriptorSha256:program.descriptorSha256,nonce:row.nonce,request:row.request,
        terminalSha256:'5'.repeat(64),frameSha256:'6'.repeat(64),pid:123,hwnd:467,creationFiletime:'134413000000000057'};
    const terminal={...close,receiptSha256:close.terminalSha256,originalHandleVerified:true};
    const authority=openAuthority({...f.inputs,readOriginal:()=>terminal,readTerminal:()=>terminal,verifyExit:()=>true});
    authority.acquire();
    const readClaim=()=>{
        const {schema,...claim}=JSON.parse(fs.readFileSync(path.join(claims,f.sessionNonce+'.json')));
        assert.equal(schema,'DECAM_ORION_ENROLLMENT_CONSUMED_V1');
        return claim;
    };
    const use=bindCustodiedSigner({bindKeyCustody,python,sid,operatorPublicKeySha256,sealedBlobSha256:h(sealed),
        readSealedBlob:()=>sealed,expectedEnrollmentNonce:f.sessionNonce,expectedOperatorGrantSha256:h(f.inputs.ownerRaw)});
    let signCount=0,drift=false;
    const options={chain:f.inputs,readClaim,readReservation:()=>({...row}),
        readPreparedStart:()=>observePreparedStart({root,scope:row,program,leaseLive:()=>true}),
        readCloseTarget:()=>({...terminal,originalParentPid:row.originalParentPid,startPermitConsumed:true}),
        actionStore:bindClaimStore(actions,directoryIdentity(actions)),
        signCustodied(payload){signCount++;const sig=use(payload);if(drift)row.activeSha256='0'.repeat(64);return sig;}};
    return {start,close,authority,row,sessionNonce:f.sessionNonce,issuer:makeIssuer(options),options,directory,actions,
        signCount:()=>signCount,induceDrift:()=>{drift=true;}};
}

const readline=require('node:readline');
const {spawn}=require('node:child_process');

const state='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json';
const current=path.join(path.dirname(state),"..","CURRENT.json");
const before=fs.readFileSync(current);
assert.equal(h(before),program.currentSha256);
assert(!fs.existsSync(state));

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
    const endpoint='\\\\.\\pipe\\DSG-MARS-DECAM-Orion-v3-fixture-'+s.sessionNonce;
    const server=start('server',endpoint),client=start('client',endpoint);
    try{
        const [serverIdentification,operatorIdentification]=await Promise.all([server.read(),client.read()]);
        assert.equal(serverIdentification.status,'IDENTITY');
        assert.equal(operatorIdentification.status,'IDENTITY');
        const broker=serverIdentification.facts,operator=operatorIdentification.facts;
        assert.equal(broker.pid,server.child.pid);assert.equal(operator.pid,client.child.pid);
        assert.equal(operator.session,interactiveSession);
        const scope={operation,reservation:s.row.reservation,session:operator.session,enrollmentNonce:s.sessionNonce};
        const entire={broker,operator,scope,expiresMs:Date.now()+(mode==='expired'?-1000:30000),
                      requests:{START_NATIVE:s.start,CLOSE_NATURAL:s.close}};
        const serverScope=mode==='wrong-enrollment'?{...scope,enrollmentNonce:'0'.repeat(32)}:scope;
        server.send(mode==='bad-client-clock'?{...entire,operator:{...operator,creationFiletime:'1'}}:
            {...entire,scope:serverScope});
        client.send(mode==='bad-server-clock'?{...entire,broker:{...broker,creationFiletime:'1'}}:entire);
        if(['wrong-enrollment','expired'].includes(mode)){
            const blocked=await server.read();
            const reason=mode==='expired'?'DECAM_BROKER_ENROLLMENT_EXPIRED':'DECAM_BROKER_BINDING';
            assert.deepEqual(blocked,{status:'RETAINED',reason});
            assert.equal((await server.done).code,13);
            assert.equal(s.signCount(),0);
            return {mode,signed:0,acknowledged:0};
        }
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
            if(['wrong-action','wrong-session'].includes(mode)&&index===0){
                client.send({ready:true,override:mode==='wrong-action'?s.close:{...s.start,session:0}});
                const blocked=await client.read();
                assert.equal(blocked.status,'RETAINED');assert.match(blocked.reason,/DECAM_BROKER_REQUEST_SCOPE/);
                assert.equal((await client.done).code,13);assert.equal(s.signCount(),0);
                return {mode,signed:0,acknowledged:0};
            }
            client.send({ready:true});
            const request=await server.read();
            assert.equal(request.status,'REQUEST');assert.equal(request.clientPid,operator.pid);
            const expected=index===0?s.start:s.close;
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
            }else{
                const permit=s.authority.close(received.request,bytes);
                assert(s.authority.consumeClose(permit,received.request));
            }
            client.send({accepted:true});acknowledged++;
        }
        assert.equal((await client.read()).status,'DONE');assert.equal((await server.read()).status,'DONE');
        assert.equal((await client.done).code,0);assert.equal((await server.done).code,0);
        assert.equal(s.signCount(),2);
        assert.equal(fs.readdirSync(s.actions).length,2);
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
    try {
        const cases=[];
        for(const mode of ['valid','bad-client-clock','bad-server-clock','wrong-action','wrong-session',
                           'wrong-enrollment','expired','modified-signature'])
            cases.push(await trial(mode));
        assert(fs.readFileSync(current).equals(before));
        assert(!fs.existsSync(state));
        console.log(JSON.stringify({cases,rawWin32NamedPipe:true,peerPidAndFiletimeChecked:true,
            separateEndpointProcesses:true,actualSignerAndVerifier:true,actualDpapiCurrentUser:true,
            simulatedAuthorityReadbacks:true,restrictedServiceAccountTested:false,
            canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
    }finally{
        const resolved=fs.realpathSync.native(scratch);
        assert.equal(path.dirname(resolved).toUpperCase(),'O:\\');
        assert(path.basename(resolved).startsWith('decam-pipe-v3-'));
        fs.rmSync(resolved,{recursive:true});
    }
})().catch(err=>{console.error(err);process.exitCode=1;});
