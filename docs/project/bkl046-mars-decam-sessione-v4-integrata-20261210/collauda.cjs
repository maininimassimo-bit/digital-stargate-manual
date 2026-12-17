'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {runSession}=require('./sessione.cjs');
const {bindR4Reader}=require('../BKL046-MARS-DECam-Lettura-FD3-Operativa-20261210/raccordo.cjs');
const {inspectInstalled,loadAdapter,runBound}=require('../BKL046-MARS-DECam-Custodia-Senza-Handle-20261209/operatore.cjs');
const {inspectObserverFiles,makeReviewedIssuer,makeWindowResponder}=require('../BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/collega.cjs');
const workspace=path.resolve(__dirname,'..');
const {bindClaimStore,directoryIdentity}=require('../BKL046-MARS-DECam-Mandato-Differenziale-20261209/consumo.cjs');

const operation='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const host='DSG-SHARED';
const slot=221;
const h=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const canonical=value=>Array.isArray(value)?'['+value.map(canonical).join(',')+']':value&&typeof value==='object'?
    '{'+Object.keys(value).sort().map(k=>JSON.stringify(k)+':'+canonical(value[k])).join(',')+'}':JSON.stringify(value);
const raw=value=>Buffer.from(canonical(value));
const roles=['arb','rq','deployment','operator','observer'];
const keys=Object.fromEntries(roles.map(role=>[role,crypto.generateKeyPairSync('ed25519')]));
const pub=key=>key.publicKey.export({format:'der',type:'spki'}).toString('base64');
const signer=(body,key)=>raw({body,signature:crypto.sign(null,raw(body),keys[key].privateKey).toString('base64')});
const trust=Object.fromEntries(roles.map(role=>[role,pub(keys[role])]));
const trustRaw=raw({schema:'DECAM_ORION_ROLE_TRUST_V2',...trust});
const program={observerKeySha256:h(keys.observer.publicKey.export({type:'spki',format:'der'})),
    observerManifestSha256:h(inspectObserverFiles(workspace)),launcherSha256:h(fs.readFileSync(process.argv[2])),
    pixInsightSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
    r4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    descriptorSha256:'44295affa83d40494c39610e7f807b8473bd4cce20658d47eb9d34fb2deee63a',slot,
    currentSha256:'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd',
    evidenceSha256:'9501c2a3fe6090b5942b7ec6d7de555398abf609af764d553a7ff7268a84c35c',
    librarySha256:'bdb18a2c039cf7a8ca95340954db7b9b30d5d47550a80a2758a8f9e03fcafef0',
    profileFragmentSha256:'82b7946636ba3be29ae988c9a6af231d88de3f4bb9e0b997ac6fb10e1b34f499',
    profileContractSha256:'fde318d71a14733c05f6aedaffc0891eeaa0849a4ce73c494409ccd3cf0d4986',
    timeBudgetSha256:h(fs.readFileSync(path.join(__dirname,'..','BKL046-MARS-DECam-Scadenze-Native-20261209','budget.json')))};
const subjectRaw=raw({schema:'DECAM_ORION_NATIVE_LAUNCHER_SUBJECT_V4',operation,host,launcherComplete:true,...program});
const subjectSha256=h(subjectRaw);
const review={schema:'DECAM_ORION_REVIEW_V1',operation,decision:'APPROVED',subjectSha256};
const arbRaw=signer({...review,role:'ARB'},'arb');
const rqRaw=signer({...review,role:'RQ',arbSha256:h(arbRaw)},'rq');
const nonces=()=>crypto.randomBytes(16).toString('hex');
function fixture(directory,readReservation){
    const claimStore=bindClaimStore(directory,directoryIdentity(directory));
    const sessionNonce=nonces();
    const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+170000};
    const enrollmentRaw=signer({schema:'DECAM_ORION_NATIVE_ENROLLMENT_V2',operation,host,subjectSha256,
        arbSha256:h(arbRaw),rqSha256:h(rqRaw),...program,...time,sessionNonce,operatorPublic:trust.operator},'deployment');
    const ownerRaw=signer({schema:'DECAM_ORION_OPERATOR_GRANT_V1',enrollmentSha256:h(enrollmentRaw),operation,sessionNonce,
        actions:['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE'],maxStarts:1,...time},'operator');
    const inputs={trustRaw,trustSha256:h(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
        readReservation,claimStore,readOriginal:()=>null,readTerminal:()=>null,
        verifyExit:()=>false,installedEvidenceSha256:program.evidenceSha256,installedLauncherSha256:program.launcherSha256,
        installedPixInsightSha256:program.pixInsightSha256,installedR4ManifestSha256:program.r4ManifestSha256,
        installedCurrentSha256:program.currentSha256,installedLibrarySha256:program.librarySha256,
        installedProfileFragmentSha256:program.profileFragmentSha256,
        installedProfileContractSha256:program.profileContractSha256,installedTimeBudgetSha256:program.timeBudgetSha256,
        installedObserverManifestSha256:program.observerManifestSha256};
    const permit=(body,expiresAtMs=time.expiresAtMs)=>signer({schema:'DECAM_ORION_ACTION_PERMIT_V1',...body,
        sessionNonce,operatorGrantSha256:h(ownerRaw),...time,expiresAtMs},'operator');
    return {permit,inputs,sessionNonce};
}

const {bindCustodiedSigner}=require('../BKL046-MARS-DECam-Firmatario-V3-20261209/custodia.cjs');
const {observePreparedStart}=require('../BKL046-MARS-DECam-Firmatario-V3-20261209/materiale.cjs');
const custodyFile='O:/BKL046-MARS-PJSR-chiave-servizio-v370/chiave.cjs';
assert.equal(h(fs.readFileSync(custodyFile)),'04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5');
const {bindKeyCustody}=require(custodyFile);
const python=process.argv[3],sid=process.argv[4];
const operatorPublicKeySha256=h(keys.operator.publicKey.export({format:'der',type:'spki'}));
const keyCustody=bindKeyCustody({python,sid,publicKeySha256:operatorPublicKeySha256});
const sealed=keyCustody.seal(keys.operator.privateKey);
const {spawn,spawnSync}=require('node:child_process');
const {once}=require('node:events');
const {createInterface}=require('node:readline');
const {observeClose}=require('../BKL046-MARS-DECam-Terminale-Differenziale-20261209/osserva.cjs');

const attachPath='O:/BKL046-MARS-roundtrip-ingresso-FITS-v2/canale.cjs';
assert.equal(h(fs.readFileSync(attachPath)),'8e096e0b80f9036657efc24199461fd454fc2959abd439919e5fbaeddc21c412');
const {attach}=require(attachPath);
const packagePath=process.argv[5];
const canonicalRoot='K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const canonicalFile=path.join(canonicalRoot,'CURRENT.json');
const canonicalActive=path.join(canonicalRoot,'state','active.json');
const evidenceEntry=path.join(__dirname,'..','BKL046-MARS-DECam-R4-Firmato-Differenziale-20261209','evidenza.py');
const windowProbe=path.join(__dirname,'..','BKL046-MARS-DECam-chiusura-custodita-20261203','finestra-prova.py');
assert.equal(h(fs.readFileSync(windowProbe)),'4b9b7a63b911c54d14f673bfb28849bd1aeebbb393984d2c3e2f3d71a0dbeca2');
const pyArgs=['-I','-S','-B'];
const lab=fs.mkdtempSync('O:/decam-r4-firmato-');
const replica=path.join(lab,'replica');

function send(child,body){
    child.stdin.write(JSON.stringify(body)+'\n');
}

function absent(file){
    try {fs.lstatSync(file);}
    catch(error){if(error.code==='ENOENT') return true; throw error;}
    return false;
}

async function receive(reader,status){
    const item=await reader.next();
    assert(!item.done);
    const reply=JSON.parse(item.value);
    assert.equal(reply.status,status);
    return reply;
}


async function run(mode){
    const directory=fs.mkdtempSync(path.join(lab,'claim-'));
    const evidence=path.join(directory,'witness-evidence.json');
    const collector=path.join(workspace,'BKL046-MARS-DECam-Lettura-FD3-Operativa-20261210','testimone.py');
    const children=[];
    function launch(args,options={stdio:['pipe','pipe','inherit']}){
        const child=spawn(python,[...pyArgs,...args],options);
        const done=once(child,'close');
        done.catch(()=>{});
        children.push({child,done});
        return children.at(-1);
    }
    function invoke(verb,row){
        const result=spawnSync(python,[...pyArgs,collector,verb,replica],
            {input:JSON.stringify(row),timeout:5000,maxBuffer:16384});
        if(result.status!==0) throw Error('DECAM_SESSION_TEST_'+verb.toUpperCase()+': '+result.stderr.toString());
        return JSON.parse(result.stdout);
    }
    const reader=bindR4Reader({invoke,request:'r4-integrated-'+nonces(),nonce:nonces(),
        reviewedUi:{slot,title:'Differential R4 fixture',windowClass:'Fixture'},
        invocations:{original:'witness-original',gradientOnly:'witness-gradientOnly',gradientAndSources:'witness-gradientAndSources'}});
    const f=fixture(directory,reader.sample);
    const actions=path.join(directory,'actions');
    fs.mkdirSync(actions);
    const sign=bindCustodiedSigner({bindKeyCustody,python,sid,operatorPublicKeySha256,sealedBlobSha256:h(sealed),
        readSealedBlob:()=>sealed,expectedEnrollmentNonce:f.sessionNonce,expectedOperatorGrantSha256:h(f.inputs.ownerRaw)});
    const imageSha256=h(fs.readFileSync(python));
    let signCount=0,challengeCount=0,releaseCalls=0,exitObserved=false,scientific;
    const startOriginal=loadAdapter(inspectInstalled(python),(file,parameters,options)=>{
        assert.equal(file,python);
        assert.equal(parameters.at(-2),'--guardian');
        const {child}=launch([evidenceEntry,'guardian',replica],options);
        const nativeWrite=child.stdin.write.bind(child.stdin);
        child.stdin.write=(value,...rest)=>{
            if(JSON.parse(value).command==='RELEASE'){
                assert.equal(scientific.child.exitCode,0);
                assert(exitObserved);
                releaseCalls++;
            }
            return nativeWrite(value,...rest);
        };
        return child;
    });
    const deadline=setTimeout(()=>children.forEach(({child})=>child.kill()),165000);
    try {
        const outcome=runSession({
            python,chain:f.inputs,reader,attachWire:attach,
            runOperator:opts=>runBound({...opts,startOriginal}),
            spawnParent(){
                scientific=launch([path.join(__dirname,'padre-prova.py'),subjectSha256,packagePath,mode,evidence,replica],
                    {stdio:['pipe','pipe','pipe','pipe']});
                scientific.child.stderr.on('data',data=>process.stderr.write(data));
                return scientific.child;
            },
            observeWindow({scope,verifiedStart,verifyOriginal,live}){
                return observeClose({root:windowRoot(),scope,
                    verifiedStart:{...scope,bindingSha256:verifiedStart.bindingSha256,startPermitConsumed:true},
                    verifyOriginal,leaseStillLive:live,captureImageSha256:imageSha256});
            },
            verifyWin32:ticket=>spawnSync(python,[...pyArgs,windowProbe,JSON.stringify(ticket)],{timeout:5000}).status===0,
            async armExit(ticket){
                const watched=launch([path.join(workspace,'BKL046-MARS-DECam-Chiusura-Firmata-R4-20261209','uscita.py')]);
                const lines=createInterface({input:watched.child.stdout,crlfDelay:Infinity});
                const replies=lines[Symbol.asyncIterator]();
                send(watched.child,ticket);
                const held=await receive(replies,'HELD');
                for(const key of ['pid','session','hwnd','creationFiletime']) assert.equal(held[key],ticket[key]);
                return async ()=>{
                    const result=await receive(replies,'EXIT');
                    assert.equal((await watched.done)[0],0);
                    lines.close();
                    exitObserved=true;
                    return result;
                };
            },
            makeSigner({scope,claim,readLease,readWindow,live}){
                const readClaim=()=>{
                    const {schema,...row}=JSON.parse(fs.readFileSync(path.join(directory,claim.sessionNonce+'.json')));
                    assert.equal(schema,'DECAM_ORION_ENROLLMENT_CONSUMED_V1');
                    return row;
                };
                const respond=makeWindowResponder({chain:f.inputs,root:workspace,readLease,readWindow,
                    verifyWin32:ticket=>spawnSync(python,[...pyArgs,windowProbe,JSON.stringify(ticket)],{timeout:5000}).status===0,
                    sign:bytes=>crypto.sign(null,bytes,keys.observer.privateKey)});
                let previous;
                return makeReviewedIssuer({chain:f.inputs,root:workspace,readClaim,readReservation:readLease,
                    readPreparedStart:()=>observePreparedStart({root:windowRoot(),scope:{...scope,...readLease()},
                        program,leaseLive:live}),
                    readWindow,readLease,exchange(challenge){
                        challengeCount++;
                        if(mode==='replayedObservation'&&previous) return previous;
                        previous=respond(challenge);
                        return previous;
                    },
                    actionStore:bindClaimStore(actions,directoryIdentity(actions)),
                    signCustodied(payload){signCount++;return sign(payload);}
                });
            },
        });
        function windowRoot(){
            const roots=fs.readdirSync(directory,{withFileTypes:true}).filter(
                item=>item.isDirectory()&&!item.isSymbolicLink()&&item.name.startsWith('window-'));
            assert.equal(roots.length,1);
            return path.join(directory,roots[0].name);
        }
        let released=false;
        if(mode==='valid'){
            const grant=await outcome;
            assert.equal(grant.released,true);
            released=true;
        }else await assert.rejects(outcome,/DECAM_FD3_PARENT_EXIT_RETAINED/);
        const result=JSON.parse(fs.readFileSync(evidence,'utf8'));
        const acquired=fs.readdirSync(replica).find(name=>name.endsWith('-acquired.json'));
        const original=fs.readdirSync(replica).find(name=>name.endsWith('-original.json'));
        const releaseFile=fs.readdirSync(replica).find(name=>name.endsWith('-released.json'));
        assert(acquired&&original);
        assert.equal(released,Boolean(releaseFile));
        assert.equal(releaseCalls,released?1:0);
        assert.equal(result.closePosted,released);
        assert.equal(signCount,released?2:1);
        assert.equal(challengeCount,released?3:2);
        if(released){
            assert.equal(result.actualStageReceipts,3);
            assert.equal(result.wireAcknowledgements,11);
            assert.equal(h(raw(result.terminalReceipt)),result.terminalSha256);
            assert(!fs.existsSync(path.join(replica,'active.json')));
        }else{
            assert(fs.readFileSync(path.join(replica,'active.json')).equals(fs.readFileSync(path.join(replica,acquired))));
        }
        return {mode,signCount,challengeCount,exitObserved,releaseCalls,released,releaseAfterParentExit:released,...result};
    }finally{
        clearTimeout(deadline);
        for(const {child,done} of children.reverse()){
            if(child.exitCode===null&&child.signalCode===null) child.kill();
            await done.catch(()=>{});
        }
        for(const local of [directory,replica]){
            if(!fs.existsSync(local))continue;
            const resolved=fs.realpathSync.native(local);
            assert.equal(path.dirname(resolved).toLowerCase(),fs.realpathSync.native(lab).toLowerCase());
            fs.rmSync(resolved,{recursive:true});
        }
    }
}

(async()=>{
    try{
        const before=fs.readFileSync(canonicalFile);
        assert.equal(h(before),program.currentSha256);
        assert(absent(canonicalActive));
        const cases=[];
        for(const mode of ['valid','replayedObservation'])cases.push(await run(mode));
        assert(fs.readFileSync(canonicalFile).equals(before));
        assert(absent(canonicalActive));
        console.log(JSON.stringify({cases,installedFd3AdapterWrapper:true,actualDpapiCurrentUser:true,
            actualProofsWithEphemeralKeys:true,actualParentStageReceipts:true,producerScientificPixelsSimulated:true,
            canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
    }finally{
        fs.rmdirSync(lab);
    }
})().catch(error=>{console.error(error);process.exitCode=1;});
