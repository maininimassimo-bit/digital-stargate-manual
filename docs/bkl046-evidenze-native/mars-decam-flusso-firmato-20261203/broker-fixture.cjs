'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const authorityPath='O:/BKL046-MARS-DECam-firmatario-20261203/autorita.cjs';
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(authorityPath)).digest('hex'),
    'eccc6f5e15daefbd61fb9054eb59d2445e2eac84b7baf1c6b9803e0ebb0ae181');
const {openAuthority}=require(authorityPath);
const issuerPath='O:/BKL046-MARS-DECam-firmatario-20261203/firmatario.cjs';
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(issuerPath)).digest('hex'),
    '49b91f9410cc8f16dfe46413616e1f3de5668ec4ffdfaa874fa74f74b10e4e69');
const {makeIssuer}=require(issuerPath);
const custodyAdapter='O:/BKL046-MARS-DECam-custodia-firmatario-20261203/custodia.cjs';
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(custodyAdapter)).digest('hex'),
    'f42ca064abb19ed5f264bda72e0c265ba629e1353fbab28f95c0509be542affb');
const {bindCustodiedSigner}=require(custodyAdapter);
const custodyPath='O:/BKL046-MARS-PJSR-chiave-servizio-v370/chiave.cjs';
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(custodyPath)).digest('hex'),
    '04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5');
const {bindKeyCustody}=require(custodyPath);
const python=process.argv[3],sid=process.argv[4];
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
const readline=require('node:readline');
const {spawn,spawnSync}=require('node:child_process');
const {makeController}=require('O:/BKL046-MARS-DECam-canale-scientifico-20261203/canale.cjs');
const {observePrepared}=require('O:/BKL046-MARS-DECam-startup-custodito-20261203/osserva.cjs');
const {observeClose}=require('O:/BKL046-MARS-DECam-chiusura-custodita-20261203/osserva.cjs');
const imagePin=h(fs.readFileSync(python));
const operatorKeyPin=h(keys.operator.publicKey.export({format:'der',type:'spki'}));
const custody=bindKeyCustody({python,sid,publicKeySha256:operatorKeyPin});
const blob=custody.seal(keys.operator.privateKey);

function activate(init){
    const {scope,grant,registry,root,mode}=init;
    assert.equal(path.normalize(registry),path.join(root,'r4-fixture-state'));
    assert.equal(path.dirname(root).toLowerCase(),'o:\\bkl046-mars-decam-gaia-parent-r4-v1');
    assert(path.basename(root).startsWith('tmp-decam-supervisor-'));
    assert.equal(scope.originalParentPid,process.ppid);
    const directory=fs.mkdtempSync(path.join(scratch,'claim-'));
    const claimStore=bindClaimStore(directory,directoryIdentity(directory));
    const actions=path.join(directory,'action');fs.mkdirSync(actions);
    const actionStore=bindClaimStore(actions,directoryIdentity(actions));
    const sessionNonce=nonces();
    const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+100000};
    const enrollmentRaw=signer({schema:'DECAM_SCIENCE_NATIVE_ENROLLMENT_V1',operation,host,subjectSha256,
        arbSha256:h(arbRaw),rqSha256:h(rqRaw),...program,...time,sessionNonce,operatorPublic:trust.operator},'deployment');
    const ownerRaw=signer({schema:'DECAM_SCIENCE_OPERATOR_GRANT_V1',enrollmentSha256:h(enrollmentRaw),operation,sessionNonce,
        actions:['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE'],maxStarts:1,...time},'operator');
    const chain={trustRaw,trustSha256:h(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
        installedEvidenceSha256:program.evidenceSha256,installedLauncherSha256:program.launcherSha256,
        installedPixInsightSha256:program.pixInsightSha256,installedR4ManifestSha256:program.r4ManifestSha256};
    let startRequest=null,startConsumed=false,closeEvidence=null,originalExit=null,watcher=null,watching=null;
    let permitsIssued=0,recorded=0;
    function readReservation(){
        const get=name=>fs.readFileSync(path.join(registry,name));
        const active=get('active.json'),original=get(scope.reservation+'-original.json');
        assert.equal(h(active),grant.activeSha256);assert.equal(h(original),grant.originalSha256);
        assert(active.equals(get(scope.reservation+'-acquired.json')));
        const lease=JSON.parse(active),record=JSON.parse(original);
        assert.equal(lease.reservation,scope.reservation);assert.equal(lease.operation,operation);
        assert.equal(record.pid,scope.originalParentPid);
        const exact=original.toString('utf8').match(/"creationFiletime"\s*:\s*([1-9][0-9]{0,19})(?=\s*[,}])/);
        assert.equal(exact?.[1],scope.originalParentFiletime);
        return {...scope,activeSha256:h(active),originalSha256:h(original)};
    }
    function live(expected){
        return expected.originalParentPid===scope.originalParentPid&&expected.reservation===readReservation().reservation;
    }
    const authority=openAuthority({...chain,readReservation,claimStore,
        readOriginal:()=>closeEvidence,
        readTerminal:()=>({...closeEvidence,receiptSha256:closeEvidence.terminalSha256}),
        verifyExit:proof=>originalExit?.pid===proof.pid&&originalExit.creationFiletime===proof.creationFiletime&&
                          originalExit.exitCode===proof.exitCode&&originalExit.windowGone===proof.windowGone&&
                          originalExit.originalHandleVerified===true,
    });
    authority.acquire();
    const sealed=bindCustodiedSigner({bindKeyCustody,python,sid,operatorPublicKeySha256:operatorKeyPin,
        sealedBlobSha256:h(blob),readSealedBlob:()=>blob,expectedEnrollmentNonce:sessionNonce,
        expectedOperatorGrantSha256:h(ownerRaw)});
    const issuer=makeIssuer({chain,readReservation,actionStore,signCustodied:sealed,
        readClaim(){
            const row=JSON.parse(fs.readFileSync(path.join(directory,sessionNonce+'.json')));
            delete row.schema;
            return row;
        },
        readPreparedStart(){
            return observePrepared({root,scope,expectedBindingSha256:startRequest.bindingSha256,leaseStillLive:live});
        },
        readCloseTarget:()=>closeEvidence,
    });
    const ui={imageSha256:imagePin,slot:221,title:'DSG DECam testimone integrato'};
    function observeWindow(expected){
        const helper='O:/BKL046-MARS-DECam-chiusura-custodita-20261203/finestra-prova.py';
        const child=spawnSync(python,['-I','-S','-B',helper,JSON.stringify(expected)],
                              {stdio:['ignore','ignore','pipe'],windowsHide:true,timeout:4000});
        return child.status===0;
    }
    async function watchExit(expected){
        watcher=spawn(python,['-I','-S','-B',path.join(__dirname,'osserva-uscita.py'),JSON.stringify(expected)],
                      {stdio:['ignore','pipe','inherit'],windowsHide:true});
        const lines=readline.createInterface({input:watcher.stdout})[Symbol.asyncIterator]();
        const ready=await lines.next();
        assert(!ready.done&&JSON.parse(ready.value).status==='BOUND');
        watching=lines.next().then(out=>{
            assert(!out.done);
            originalExit=JSON.parse(out.value);
            assert.equal(originalExit.status,'EXIT');
        });
        watching.catch(()=>{});
    }
    const controller=makeController({scope,guard:live,authority,reviewedUi:ui,descriptorSha256:program.descriptorSha256,
        issueStartPacket(body,signal){
            startRequest={...body};
            const packet=issuer(body,signal);
            permitsIssued++;
            return packet;
        },
        async issueClosePacket(body,signal){
            if(mode==='expired-close') throw Error('DECAM_CHANNEL_CLOSE_EXPIRED');
            closeEvidence=observeClose({root,scope,verifiedStart:{...startRequest,
                originalParentPid:scope.originalParentPid,startPermitConsumed:startConsumed},
                verifyOriginal:observeWindow,leaseStillLive:live,captureImageSha256:imagePin});
            await watchExit(closeEvidence);
            const packet=issuer(body,signal);
            permitsIssued++;
            return packet;
        },
        recordOutcome(proof,release){
            assert.equal(release.reservation,scope.reservation);
            assert.equal(release.action,'RELEASE');
            recorded++;
            return proof.pid===originalExit.pid;
        }});
    return {
        init:{ui,descriptorSha256:program.descriptorSha256},
        async answer(line){
            const request=JSON.parse(line);
            if(request.verb==='OUTCOME'&&watching) await watching;
            const response=await controller(Buffer.from(line));
            if(response.error===null&&request.verb==='CONSUME_START') startConsumed=true;
            return response;
        },
        summary(){return {permitsIssued,recorded,originalExit};},
        close(){
            if(watcher?.exitCode===null&&watcher?.signalCode===null) watcher.kill();
            fs.rmSync(path.join(directory,sessionNonce+'.json'),{force:true});
            for(const filename of fs.readdirSync(actions)) fs.unlinkSync(path.join(actions,filename));
            fs.rmdirSync(actions);fs.rmdirSync(directory);
        }
    };
}

(async()=>{
    let broker;
    try{
        for await(const line of readline.createInterface({input:process.stdin})){
            if(!broker){
                broker=activate(JSON.parse(line));
                process.stdout.write(JSON.stringify(broker.init)+'\n');
                continue;
            }
            if(line==='REPORT'){process.stdout.write(JSON.stringify(broker.summary())+'\n');continue;}
            const response=await broker.answer(line);
            process.stdout.write(JSON.stringify(response)+'\n');
        }
    }finally{
        if(broker) broker.close();
        blob.fill(0);
        fs.rmdirSync(scratch);
    }
})().catch(err=>{process.stderr.write(String(err.stack));process.exitCode=1;});