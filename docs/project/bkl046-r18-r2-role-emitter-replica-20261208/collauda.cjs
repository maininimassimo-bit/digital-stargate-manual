'use strict';

const assert=require('node:assert/strict');
const cp=require('node:child_process');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {once}=require('node:events');
const request=require('./richieste.cjs');
const {expectedComment}=require('./emettitore.cjs');

const repo='O:/BKL046-API-probe-R4-Autorita-Comune-R18-R2-20261208';
const oldFixture=path.join(repo,'collauda.cjs');
const raw=fs.readFileSync(oldFixture);
assert.equal(request.sha(raw),'bc264a56ce3631b76ba1a21228e50ecb5fbd67b51c9dfa30c481375653505c26');
assert.equal(request.sha(fs.readFileSync(path.join(repo,'common_review.cjs'))),
    'e0c4e39e839a9bc3951f1a77d451304463b272b9a916a7dcf65b9d16a655f8f6');
assert.equal(request.sha(fs.readFileSync(path.join(repo,'protected_entry.cjs'))),
    'f55d58c1b882bf02a915113253f92b9108808218f9a7162c0d1972e99509a0ac');
const text=raw.toString('utf8');
const anchor='const checks=[];';
assert.equal(text.split(anchor).length,2);
const fromFixture=vm.runInThisContext('(function(require){'+text.slice(0,text.indexOf(anchor))+
    'return {subjects,createCommonReviewAssembler,prepareCommonCandidate};})');
const common=fromFixture(require('node:module').createRequire(oldFixture));
const b64=data=>data.toString('base64');

async function within(promise){
    let timer;
    try{
        return await Promise.race([promise,new Promise((_,reject)=>{
            timer=setTimeout(()=>reject(Error('R18_FIXTURE_TIMEOUT')),8000);
        })]);
    }finally{
        clearTimeout(timer);
    }
}

async function start(role){
    const child=cp.fork(path.join(__dirname,'testimone.cjs'),[role],{windowsHide:true,silent:true});
    const closed=once(child,'exit');
    const [hello]=await within(once(child,'message'));
    assert.equal(hello.role,role);
    assert.equal(hello.pid,child.pid);
    assert(hello.ready);
    return {child,hello,closed};
}
async function send(worker,details){
    const answer=once(worker.child,'message');
    worker.child.send(details);
    return (await within(answer))[0];
}
async function main(){
    assert.equal(process.env.COMPUTERNAME.toUpperCase(),'DSG-SHARED');
    const started=[];
    try{
        const arb=await start('ARB'); started.push(arb);
        const rq=await start('RQ'); started.push(rq);
        assert.notEqual(arb.child.pid,rq.child.pid);
        const policy=request.candidatePolicy(arb.hello.spki,rq.hello.spki);
        const pin=request.sha(policy);
        const requests=request.openRequests(policy,pin);
        const owner={author:'maininimassimo-bit',association:'OWNER',id:111,
            url:'https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659#issuecomment-111',
            body:expectedComment(policy)};
        const args={policyRaw:b64(policy),attestedPolicySha256:pin,owner,bodyRaw:b64(requests.arbRequest())};
        const refused={};
        const reject=async function(label,worker,details,reason,vaultReads=0){
            assert.deepEqual(await send(worker,details),{ok:false,reason,vaultReads},label);
            refused[label]={reason,vaultReads};
        };
        await reject('unattestedPolicy',arb,{...args,attestedPolicySha256:null},'R18_ATTESTED_POLICY_REQUIRED');
        await reject('foreignOwner',arb,{...args,fault:'foreignOwner'},'R18_OWNER_ATTESTATION_SOURCE');
        await reject('historicalScope',arb,{...args,owner:{...owner,body:'ATTESTO LE CHIAVI BKL-046 MARS v12'}},
                     'R18_OWNER_ATTESTATION_SCOPE');
        await reject('wrongToken',arb,{...args,fault:'wrongToken'},'R18_ROLE_TOKEN_DRIFT');
        await reject('technicalDrift',arb,{...args,fault:'technicalDrift'},'R18_TECHNICAL_PIN');
        await reject('alteredRequest',arb,{...args,bodyRaw:b64(Buffer.from('{}'))},'R18_ROLE_REQUEST_SCOPE');
        await reject('rqWithoutArb',rq,args,'R18_PACKET_SIZE');
        await reject('ownerChangedAfterSign',arb,{...args,fault:'ownerDrift'},'R18_OWNER_ATTESTATION_DRIFT',1);
        await reject('tokenChangedAfterSign',arb,{...args,fault:'tokenDrift'},'R18_ROLE_TOKEN_DRIFT',1);
        await reject('wrongVaultKey',arb,{...args,fault:'wrongVaultKey'},'R18_ROLE_SIGNATURE',1);
        const ar=await send(arb,args);
        assert(ar.ok && ar.vaultReads===1 && ar.replay==='R18_ROLE_REQUEST_CONSUMED');
        const signedArbRaw=Buffer.from(ar.receipt,'base64');
        const scoped={...args,bodyRaw:b64(requests.rqRequest(signedArbRaw)),signedArbRaw:ar.receipt};
        const alien=JSON.parse(signedArbRaw);
        alien.signature=Buffer.alloc(64).toString('base64');
        await reject('rqAlteredArb',rq,{...scoped,signedArbRaw:b64(request.encode(alien))},'R18_ARB_SIGNATURE');
        const rr=await send(rq,scoped);
        assert(rr.ok && rr.vaultReads===1 && rr.replay==='R18_ROLE_REQUEST_CONSUMED');
        const input={...common.subjects,signedArbRaw,signedRqRaw:Buffer.from(rr.receipt,'base64')};
        const resulting=common.createCommonReviewAssembler(policy,pin)(input);
        assert.equal(resulting.subjectSha256,request.SUBJECT);
        assert.throws(()=>common.prepareCommonCandidate(policy,input),/TRUST_ANCHOR_REQUIRED/);
        console.log(JSON.stringify({schema:'BKL046_R18_R2_REVIEW_EMITTER_REPLICA_V1',
            separateRoleProcesses:true,ephemeralKeys:true,exactArbRqPairVerified:true,
            replayRejected:true,rejected:refused,productionPolicyAttested:false,
            productionReceiptsIssued:false,servicesStarted:false,protectedEntryStillClosed:true,
            canonicalRegistryAccessed:false,nativeAdmissionRequested:false},null,2));
    }finally{
        for(const child of started){
            if(child.child.connected) child.child.disconnect();
            const [code,signal]=await within(child.closed);
            assert.equal(code,0);
            assert.equal(signal,null);
        }
    }
}
main().catch(error=>{console.error(error);process.exitCode=1;});