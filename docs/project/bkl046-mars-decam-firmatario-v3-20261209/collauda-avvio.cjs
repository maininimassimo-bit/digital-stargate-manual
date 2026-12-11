'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {openAuthority}=require('./autorita.cjs');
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

const {makeIssuer}=require('./firmatario.cjs');
const {bindCustodiedSigner}=require('./custodia.cjs');
const {observePreparedStart}=require('./materiale.cjs');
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
const attachPath='O:/BKL046-MARS-roundtrip-ingresso-FITS-v2/canale.cjs';
assert.equal(h(fs.readFileSync(attachPath)),'8e096e0b80f9036657efc24199461fd454fc2959abd439919e5fbaeddc21c412');
const {attach}=require(attachPath);
const packagePath=process.argv[5];
const canonicalRoot='K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const canonicalFile=path.join(canonicalRoot,'CURRENT.json');
const canonicalActive=path.join(canonicalRoot,'state','active.json');
const evidenceEntry=path.join(__dirname,'..','BKL046-MARS-DECam-R4-Firmato-Differenziale-20261209','evidenza.py');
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
    const deadline=setTimeout(()=>children.forEach(({child})=>child.kill()),45000);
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
            request:'r4-integration-'+ready.reservation};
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
        const authority=openAuthority(f.inputs);
        const claim=authority.acquire();
        assert.equal(h(fs.readFileSync(path.join(directory,claim.sessionNonce+'.json'))),claim.claimSha256);

        const nonce=nonces();
        const actions=path.join(directory,'actions');
        fs.mkdirSync(actions);
        const readClaim=()=>{
            const {schema,...row}=JSON.parse(fs.readFileSync(path.join(directory,claim.sessionNonce+'.json')));
            assert.equal(schema,'DECAM_ORION_ENROLLMENT_CONSUMED_V1');
            return row;
        };
        const sign=bindCustodiedSigner({bindKeyCustody,python,sid,operatorPublicKeySha256,sealedBlobSha256:h(sealed),
            readSealedBlob:()=>sealed,expectedEnrollmentNonce:f.sessionNonce,expectedOperatorGrantSha256:h(f.inputs.ownerRaw)});
        let signCount=0;
        const issuer=makeIssuer({chain:f.inputs,readClaim,readReservation:()=>observe().node,
            readPreparedStart:()=>observePreparedStart({root:directory,scope:{...scope,...baseline.node,nonce},
                program,leaseLive:()=>canonical(observe())===canonical(baseline)}),
            readCloseTarget:()=>null,actionStore:bindClaimStore(actions,directoryIdentity(actions)),
            signCustodied(payload){signCount++;return sign(payload);}});
        const profile={slot,title:'Differential R4 fixture',windowClass:'Fixture'};
        let requested,consumed=0;
        const controller=makeController({
            scope,
            guard(seen){
                if(seen.originalParentPid!==scientific.child.pid||scientific.child.exitCode!==null) return false;
                try{return canonical(observe())===canonical(baseline);}
                catch{return false;}
            },
            authority:{...authority,consumeStart(permit,request){
                assert.deepEqual(request,requested);
                const result=authority.consumeStart(permit,request);
                consumed++;
                return result;
            }},
            issueStartPacket(target){
                requested=target;
                const permit=issuer(target);
                return mode==='altered'?f.permit({...target,entrySha256:'0'.repeat(64)}):permit;
            },
            issueClosePacket:()=>{throw Error('Close is outside this witness');},
            recordOutcome:()=>false,reviewedUi:profile,descriptorSha256:program.descriptorSha256,
        });
        const wire=attach(scientific.child,controller);
        send(scientific.child,[scope,profile,packagePath,mode,evidence,binding,nonce,program.timeBudgetSha256]);
        const [exit]=await scientific.done;
        assert.equal(exit,0);
        assert.equal(wire(),null);
        const result=JSON.parse(fs.readFileSync(evidence,'utf8'));
        assert.equal(consumed,mode==='valid'?1:0);
        assert.equal(signCount,['valid','altered'].includes(mode)?1:0);
        if(mode==='valid'){
            assert.equal(result.exitCode,37);
            assert.equal(result.replayRefused,true);
            assert.equal(result.entrySha256,requested.entrySha256);
            assert.equal(result.bindingSha256,requested.bindingSha256);
        }else assert.equal(result.witnessStarted,false);
        send(guardian.child,{command:'RELEASE'});
        await receive(replies,'LEASE_RELEASED');
        assert.equal((await guardian.done)[0],0);
        const released=JSON.parse(fs.readFileSync(releasePath));
        assert.equal(released.reservation,scope.reservation);
        assert.equal(released.parentExitCode,exit);
        assert(!fs.existsSync(path.join(replica,'active.json')));
        assert(fs.readFileSync(acquiredPath).equals(acquired));
        assert(fs.readFileSync(originalPath).equals(original));
        return {mode,consumed,signCount,...result,windowsParentBound:true,replicaReleased:true};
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

(async()=>{
    try {
        const before=fs.readFileSync(canonicalFile);
        assert.equal(h(before),program.currentSha256);
        assert(absent(canonicalActive));
        const cases=[];
        for(const mode of ['valid','altered','fragment','contract']) cases.push(await run(mode));
        assert(fs.readFileSync(canonicalFile).equals(before));
        assert(absent(canonicalActive));
        console.log(JSON.stringify({cases,independentNodePeerSamples:true,originalPythonGuard:true,
            installedCoordinatorInReplica:true,ephemeralEd25519Signatures:true,actualDpapiCurrentUser:true,alteredProfileInputsRejected:true,
            canonicalAdmissionRequested:false,
            canonicalCurrentUnchanged:true,pixInsightStarted:false},null,2));
    }finally{
        fs.rmdirSync(lab);
    }
})().catch(error=>{console.error(error);process.exitCode=1;});

