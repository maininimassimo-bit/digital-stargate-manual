'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {openAuthority,verifyChain}=require('./autorita.cjs');
const {inspectObserverFiles,makeReviewedIssuer,makeWindowResponder}=require('./collega.cjs');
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
const {makeController}=require('../BKL046-MARS-DECam-Canale-Differenziale-20261209/canale.cjs');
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

function command(verb,args=[],input){
    const reply=spawnSync(python,[...pyArgs,evidenceEntry,verb,...args],{input,timeout:5000,maxBuffer:16384});
    if(reply.status!==0) throw Error('DECAM_R4_PEER_OBSERVATION');
    return JSON.parse(reply.stdout);
}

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
    const children=[];
    function launch(args){
        const child=spawn(python,[...pyArgs,...args],{stdio:['pipe','pipe','inherit']});
        children.push({child,done:once(child,'close')});
        return children.at(-1);
    }
    const guardian=launch([evidenceEntry,'guardian',replica]);
    const guardianLines=createInterface({input:guardian.child.stdout,crlfDelay:Infinity});
    const replies=guardianLines[Symbol.asyncIterator]();
    const deadline=setTimeout(()=>children.forEach(({child})=>child.kill()),165000);
    try {
        const ready=await receive(replies,'LEASE_READY');
        const scientific=launch([path.join(__dirname,'padre-prova.py')]);
        const identity=command('identity',[String(scientific.child.pid)]);
        assert.equal(identity.pid,scientific.child.pid);
        send(guardian.child,{command:'BIND_ORIGINAL',pid:identity.pid,creationFiletime:identity.creationFiletime});
        const ack=await receive(replies,'ORIGINAL_BOUND');
        assert.deepEqual(ack,{pid:identity.pid,creationFiletime:identity.creationFiletime,callerPid:process.pid,
            status:'ORIGINAL_BOUND'});
        const acquiredPath=path.join(replica,ready.reservation+'-acquired.json');
        const originalPath=path.join(replica,ready.reservation+'-original.json');
        const releasePath=path.join(replica,ready.reservation+'-released.json');
        const acquired=fs.readFileSync(acquiredPath);
        const original=fs.readFileSync(originalPath);
        const scope={operation,reservation:ready.reservation,originalParentPid:identity.pid,
            session:identity.session,originalParentFiletime:identity.creationFiletime,
            request:'r4-integration-'+ready.reservation,nonce:nonces(),descriptorSha256:program.descriptorSha256};
        const grant={operation,reservation:scope.reservation,milestone:'BKL-046',guardianPid:guardian.child.pid,
            currentSha256:program.currentSha256,r4ManifestSha256:program.r4ManifestSha256,
            activeSha256:h(acquired),originalSha256:h(original)};
        const binding={scope,ack,grant,guardian_pid:guardian.child.pid,state:replica};
        const observe=()=>command('observe',[],JSON.stringify(binding));
        const baseline=observe();
        assert.equal(baseline.node.originalParentPid,identity.pid);
        assert.equal(baseline.renderer.parentFiletime,identity.creationFiletime);
        assert.equal(baseline.node.originalSha256,grant.originalSha256);
        const f=fixture(directory,()=>observe().node);
        assert.throws(()=>openAuthority({...f.inputs,installedProfileFragmentSha256:'0'.repeat(64)}),
                      /MARS_AUTH_DIFFERENTIAL_MATERIAL/);
        assert.throws(()=>openAuthority({...f.inputs,installedProfileContractSha256:'0'.repeat(64)}),
                      /MARS_AUTH_DIFFERENTIAL_MATERIAL/);
        assert.throws(()=>openAuthority({...f.inputs,installedTimeBudgetSha256:'0'.repeat(64)}),
                      /MARS_AUTH_DIFFERENTIAL_MATERIAL/);
        const imageSha256=h(fs.readFileSync(python));
        let requested,consumed=0,closeRequest,exitEvidence,windowWaiter,releaseGrant,startExpires;
        const live=()=>{
            if(scientific.child.exitCode!==null) return false;
            try{return canonical(observe())===canonical(baseline);}
            catch{return false;}
        };
        const verifyWin32=ticket=>spawnSync(python,[...pyArgs,windowProbe,JSON.stringify(ticket)],{timeout:5000}).status===0;
        function readWindow(verifyOriginal){
            return observeClose({root:windowRoot(),scope,
                verifiedStart:{...scope,bindingSha256:requested.bindingSha256,startPermitConsumed:consumed===1},
                verifyOriginal,
                leaseStillLive:live,captureImageSha256:imageSha256});
        }
        const verifiedWindow=()=>readWindow(verifyWin32);
        const authority=openAuthority({...f.inputs,readOriginal:verifiedWindow,
            readTerminal(){const value=verifiedWindow();return {...value,receiptSha256:value.terminalSha256};},
            verifyExit(proof){
                return exitEvidence?.originalHandleVerified===true&&exitEvidence.windowGone===true&&
                    ['pid','creationFiletime','exitCode'].every(key=>exitEvidence[key]===proof[key])&&
                    exitEvidence.hwnd===closeRequest.hwnd&&exitEvidence.session===scope.session;
            }
        });
        const claim=authority.acquire();
        assert.equal(h(fs.readFileSync(path.join(directory,claim.sessionNonce+'.json'))),claim.claimSha256);

        const actions=path.join(directory,'actions');
        fs.mkdirSync(actions);
        const readClaim=()=>{
            const {schema,...row}=JSON.parse(fs.readFileSync(path.join(directory,claim.sessionNonce+'.json')));
            assert.equal(schema,'DECAM_ORION_ENROLLMENT_CONSUMED_V1');
            return row;
        };
        const sign=bindCustodiedSigner({bindKeyCustody,python,sid,operatorPublicKeySha256,sealedBlobSha256:h(sealed),
            readSealedBlob:()=>sealed,expectedEnrollmentNonce:f.sessionNonce,expectedOperatorGrantSha256:h(f.inputs.ownerRaw)});
        let signCount=0,closePermitAfterStartExpiry;
        const windowRoot=()=>{
            const roots=fs.readdirSync(directory,{withFileTypes:true}).filter(
                item=>item.isDirectory()&&!item.isSymbolicLink()&&item.name.startsWith('window-'));
            assert.equal(roots.length,1);
            return path.join(directory,roots[0].name);
        };
        let challengeCount=0,previousProof=null;
        const observerLease=()=>({...observe().node,originalParentFiletime:scope.originalParentFiletime});
        const respond=makeWindowResponder({chain:f.inputs,root:workspace,readLease:observerLease,readWindow,verifyWin32,
            sign:raw=>crypto.sign(null,raw,keys.observer.privateKey)});
        const issuer=makeReviewedIssuer({chain:f.inputs,root:workspace,readClaim,readReservation:()=>observe().node,
            readPreparedStart:()=>observePreparedStart({root:windowRoot(),scope:{...scope,...baseline.node},
                program,leaseLive:live}),
            readWindow,readLease:observerLease,
            exchange(challenge){
                challengeCount++;
                if(mode==='replayedObservation'&&previousProof) return previousProof;
                previousProof=respond(challenge);
                return previousProof;
            },
            actionStore:bindClaimStore(actions,directoryIdentity(actions)),
            signCustodied(payload){signCount++;return sign(payload);}
        });
        const profile={slot,title:'Differential R4 fixture',windowClass:'Fixture'};
        const controller=makeController({
            scope,
            guard:seen=>seen.originalParentPid===scientific.child.pid&&live(),
            authority:{...authority,consumeStart(permit,request){
                assert.deepEqual(request,requested);
                const result=authority.consumeStart(permit,request);
                consumed++;
                return result;
            }},
            issueStartPacket(target){
                requested=target;
                const packet=issuer(target);
                startExpires=JSON.parse(packet).body.expiresAtMs;
                return packet;
            },
            async issueClosePacket(target){
                closeRequest=target;
                const ticket=verifiedWindow();
                assert.equal(ticket.frameSha256,target.frameSha256);
                const readerChild=launch([path.join(__dirname,'..','BKL046-MARS-DECam-Chiusura-Firmata-R4-20261209','uscita.py')]);
                const lines=createInterface({input:readerChild.child.stdout,crlfDelay:Infinity});
                windowWaiter={child:readerChild,lines,reader:lines[Symbol.asyncIterator]()};
                send(readerChild.child,ticket);
                const held=await receive(windowWaiter.reader,'HELD');
                for(const key of ['pid','session','hwnd','creationFiletime']) assert.equal(held[key],target[key]);
                closePermitAfterStartExpiry=Date.now()>startExpires;
                if(mode==='wrongFrame'){
                    const wrong={...target,frameSha256:'0'.repeat(64)};
                    assert.throws(()=>issuer(wrong),/DECAM_ISSUER_CLOSE_SCOPE/);
                    // An independently signed but wrong packet must also be refused by the client.
                    return f.permit(wrong);
                }
                return issuer(target);
            },
            recordOutcome(proof,grant){
                assert.equal(grant.action,'RELEASE');
                assert.equal(grant.reservation,proof.reservation);
                assert.equal(grant.claimSha256,claim.claimSha256);
                assert.equal(releaseGrant,undefined);
                releaseGrant=grant;
                return true;
            },
            reviewedUi:profile,descriptorSha256:program.descriptorSha256,signerDeadlineMs:12000,
        });
        const wire=attach(scientific.child,async request=>{
            if(JSON.parse(request).verb==='OUTCOME'){
                exitEvidence=await receive(windowWaiter.reader,'EXIT');
                assert.equal((await windowWaiter.child.done)[0],0);
                windowWaiter.lines.close();
            }
            return controller(request);
        });
        send(scientific.child,[scope,profile,packagePath,mode,evidence,binding]);
        const [exit]=await scientific.done;
        assert.equal(exit,0);
        assert.equal(wire(),null);
        const result=JSON.parse(fs.readFileSync(evidence,'utf8'));
        assert.equal(consumed,1);
        assert.equal(signCount,["wrongFrame","replayedObservation"].includes(mode)?1:2);
        if(mode==='valid') assert.equal(challengeCount,3);
        if(mode==='replayedObservation') assert.equal(challengeCount,2);
        if(mode==='valid'){
            assert.equal(result.exitCode,0);
            assert.equal(result.actualStageReceipts,3);
            assert.equal(result.wireAcknowledgements,11);
            assert.equal(result.closePosted,true);
            assert.equal(result.frameSha256,closeRequest.frameSha256);
            assert.equal(releaseGrant.reservation,scope.reservation);
            assert(exitEvidence.windowGone&&exitEvidence.originalHandleVerified);
        }else{
            assert.equal(result.closePosted,mode==='wrongExit');
            assert.equal(releaseGrant,undefined);
            assert(fs.readFileSync(path.join(replica,'active.json')).equals(acquired));
            assert(absent(releasePath));
            return {mode,consumed,signCount,challengeCount,...result,windowsParentBound:true,replicaReleased:false,
                originalReservationPreserved:true};
        }
        send(guardian.child,{command:'RELEASE'});
        await receive(replies,'LEASE_RELEASED');
        assert.equal((await guardian.done)[0],0);
        const releasedRaw=fs.readFileSync(releasePath);
        const released=JSON.parse(releasedRaw);
        assert.equal(released.reservation,scope.reservation);
        assert.equal(released.parentExitCode,exit);
        assert(!fs.existsSync(path.join(replica,'active.json')));
        assert(fs.readFileSync(acquiredPath).equals(acquired));
        assert(fs.readFileSync(originalPath).equals(original));
        assert.equal(h(raw(result.terminalReceipt)),result.terminalSha256);
        return {mode,consumed,signCount,challengeCount,...result,windowsParentBound:true,independentOriginalExit:true,
            closeAfterStartPermitExpired:closePermitAfterStartExpiry,replicaReleased:true,
            replicaRecordSha256:{acquired:h(acquired),original:h(original),released:h(releasedRaw)}};
    } finally {
        clearTimeout(deadline);
        guardianLines.close();
        for(const {child,done} of children.reverse()){
            if(child.exitCode===null&&child.signalCode===null) child.kill();
            await done.catch(()=>{});
        }
        for(const local of [directory,replica]){
            if(!fs.existsSync(local))continue;
            fs.rmSync(local,{recursive:true});
        }
    }
}

function reviewRejections(){
    const directory=fs.mkdtempSync(path.join(lab,'chain-'));
    try {
        const {inputs}=fixture(directory,()=>null);
        assert.equal(verifyChain(inputs).program.observerKeySha256,program.observerKeySha256);
        function trustVariant(key){
            const modified=raw({schema:'DECAM_ORION_ROLE_TRUST_V2',...trust,observer:key});
            return {...inputs,trustRaw:modified,trustSha256:h(modified)};
        }
        assert.throws(()=>verifyChain(trustVariant(trust.operator)),/MARS_AUTH_INDEPENDENT_ROLES/);
        const replacement=pub(crypto.generateKeyPairSync('ed25519'));
        assert.throws(()=>verifyChain(trustVariant(replacement)),/MARS_AUTH_SUBJECT_SCOPE/);
        assert.throws(()=>verifyChain({...inputs,installedObserverManifestSha256:'0'.repeat(64)}),
            /MARS_AUTH_SUBJECT_SCOPE/);
        const {observerManifestSha256,observerKeySha256,...old}=JSON.parse(subjectRaw);
        const oldSubject=raw({...old,schema:'DECAM_ORION_NATIVE_LAUNCHER_SUBJECT_V3'});
        assert.throws(()=>verifyChain({...inputs,subjectRaw:oldSubject,subjectSha256:h(oldSubject)}),/MARS_AUTH_FIELDS/);
        const altered=raw({...JSON.parse(subjectRaw),observerKeySha256:'0'.repeat(64)});
        assert.throws(()=>verifyChain({...inputs,subjectRaw:altered,subjectSha256:h(altered)}),/MARS_AUTH_SUBJECT_SCOPE/);
        const oldEnrollment={...JSON.parse(inputs.enrollmentRaw).body,schema:'DECAM_ORION_NATIVE_ENROLLMENT_V1'};
        assert.throws(()=>verifyChain({...inputs,enrollmentRaw:signer(oldEnrollment,'deployment')}),
            /MARS_AUTH_ENROLLMENT_SCOPE/);
        return ['observer-role-reused','observer-key-substituted','observer-transport-drift','v3-subject',
            'changed-subject-observer-hash','old-enrollment'];
    }finally{
        fs.rmdirSync(directory);
    }
}

(async()=>{
    try {
        const before=fs.readFileSync(canonicalFile);
        assert.equal(h(before),program.currentSha256);
        assert(absent(canonicalActive));
        const rejected=reviewRejections();
        const cases=[];
        for(const mode of process.argv[6] ? [process.argv[6]] : ['valid','replayedObservation']) cases.push(await run(mode));
        assert(fs.readFileSync(canonicalFile).equals(before));
        assert(absent(canonicalActive));
        console.log(JSON.stringify({cases,rejected,independentNodePeerSamples:true,originalPythonGuard:true,
            installedCoordinatorInReplica:true,ephemeralEd25519Signatures:true,actualDpapiCurrentUser:true,
            actualParentStageReceipts:true,producerScientificPixelsSimulated:true,sessionZeroServiceQualified:false,
            canonicalAdmissionRequested:false,
            canonicalCurrentUnchanged:true,pixInsightStarted:false},null,2));
    }finally{
        fs.rmdirSync(lab);
    }
})().catch(error=>{console.error(error);process.exitCode=1;});

