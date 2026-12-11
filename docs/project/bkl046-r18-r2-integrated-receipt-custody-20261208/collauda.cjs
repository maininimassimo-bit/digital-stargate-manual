'use strict';

const assert=require('node:assert/strict');
const cp=require('node:child_process');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const readline=require('node:readline');
const {once}=require('node:events');
const request=require('./richieste.cjs');
const {expectedComment}=require('./emettitore.cjs');

const R18='O:/BKL046-API-probe-R4-Autorita-Comune-R18-R2-20261208';
const old=path.join(R18,'collauda.cjs');
const raw=fs.readFileSync(old);
assert.equal(request.sha(raw),'bc264a56ce3631b76ba1a21228e50ecb5fbd67b51c9dfa30c481375653505c26');
assert.equal(request.sha(fs.readFileSync(path.join(R18,'common_review.cjs'))),
    'e0c4e39e839a9bc3951f1a77d451304463b272b9a916a7dcf65b9d16a655f8f6');
const source=raw.toString('utf8');
const anchor='const checks=[];';
assert.equal(source.split(anchor).length,2);
const init=vm.runInThisContext('(function(require){'+source.slice(0,source.indexOf(anchor))+
    'return {subjects,createCommonReviewAssembler};})');
const common=init(require('node:module').createRequire(old));
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
assert.equal(request.sha(fs.readFileSync(python)),'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d');
const b64=data=>data.toString('base64');

async function within(promise,limit=12000){
    let timer;
    try{
        return await Promise.race([promise,new Promise((_,reject)=>{
            timer=setTimeout(()=>reject(Error('R18_REPLICA_TIMEOUT')),limit);
        })]);
    }finally{
        clearTimeout(timer);
    }
}
async function start(role){
    const child=cp.fork(path.join(__dirname,'testimone.cjs'),[role],{windowsHide:true,silent:true});
    const closed=once(child,'exit');
    const [hello]=await within(once(child,'message'));
    assert(hello.ready && hello.role===role && hello.pid===child.pid);
    return {child,hello,closed};
}
async function signer(worker,args){
    const answer=once(worker.child,'message');
    worker.child.send(args);
    const [signed]=await within(answer);
    assert(signed.ok && signed.vaultReads===1 && signed.replay==='R18_ROLE_REQUEST_CONSUMED');
    return signed.receipt;
}
async function transaction(root,worker,details,{stop='none',ownerChanges='none'}={}){
    const child=cp.spawn(python,['-I','-S','-B',path.join(__dirname,'transazione.py'),root],
                         {windowsHide:true,stdio:['pipe','pipe','pipe']});
    const closed=once(child,'close');
    const lines=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
    let errors='',calls=0,sequence=0,answer;
    let ownerRevision=ownerChanges==='before'?'0'.repeat(64):details.ownerRevision;
    child.stderr.on('data',data=>{errors+=data.toString();});
    child.stdin.on('error',error=>{if(error.code!=='EPIPE') errors+=error.message;});
    function send(data){
        child.stdin.write(JSON.stringify(data)+'\n');
    }
    send({schema:'R18_JOURNAL_REPLICA_FRAME_V1',role:worker.hello.role,subject:request.SUBJECT,
        policy:details.policyRaw,policySha256:details.attestedPolicySha256,body:details.bodyRaw,
        arbReceipt:details.signedArbRaw??null,ownerRevision:details.ownerRevision,stop});
    try{
        while(true){
            const row=await within(lines.next());
            if(row.done) break;
            const value=JSON.parse(row.value);
            if(value.status!==undefined){
                assert(!answer);
                answer=value;
                continue;
            }
            assert.equal(value.sequence,++sequence);
            if(value.command==='owner') send({sequence,revision:ownerRevision});
            else if(value.command==='issue'){
                calls++;
                assert.equal(calls,1);
                const receipt=await signer(worker,details);
                if(ownerChanges==='whileSigning') ownerRevision='0'.repeat(64);
                send({sequence,receipt});
            }else assert.fail('Unexpected transaction frame');
        }
        const [code,signal]=await within(closed);
        assert.equal(errors,'');
        assert.equal(signal,null);
        assert.equal(code,stop==='none'?0:37);
        return {answer,calls};
    }finally{
        child.stdin.end();
        if(child.exitCode===null && child.signalCode===null){
            child.kill();
            await within(closed);
        }
    }
}

async function main(){
    assert.equal(process.env.COMPUTERNAME.toUpperCase(),'DSG-SHARED');
    const root=fs.realpathSync(__dirname);
    assert(/^O:\\/i.test(root));
    const lab=fs.mkdtempSync(path.join(root,'r18-integrated-journal-'));
    assert.equal(path.dirname(fs.realpathSync(lab)),root);
    const started=[];
    try{
        const arb=await start('ARB'); started.push(arb);
        const rq=await start('RQ'); started.push(rq);
        assert.notEqual(arb.child.pid,rq.child.pid);
        const policy=request.candidatePolicy(arb.hello.spki,rq.hello.spki);
        const pin=request.sha(policy);
        const body=expectedComment(policy);
        const owner={author:'maininimassimo-bit',association:'OWNER',id:111,
            url:'https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659#issuecomment-111',body};
        const requests=request.openRequests(policy,pin);
        const args={policyRaw:b64(policy),attestedPolicySha256:pin,owner,bodyRaw:b64(requests.arbRequest()),
                    ownerRevision:request.sha(request.encode(owner))};
        const folders={};
        for(const leaf of ['arb','rq','changed','late']){
            folders[leaf]=path.join(lab,leaf);
            fs.mkdirSync(folders[leaf]);
        }
        assert.deepEqual(await transaction(folders.arb,arb,args,{stop:'staged'}),{answer:undefined,calls:1});
        assert.deepEqual(await transaction(folders.arb,arb,args,{ownerChanges:'before'}),
            {answer:{status:'REFUSED',reason:'R18_TRANSACTION_OWNER_CHANGED'},calls:0});
        const attested=await transaction(folders.arb,arb,args);
        assert.equal(attested.calls,0);
        assert.equal(attested.answer.status,'RECOVERED');
        const signedArbRaw=Buffer.from(attested.answer.receipt,'base64');
        const rqArgs={...args,bodyRaw:b64(requests.rqRequest(signedArbRaw)),signedArbRaw:attested.answer.receipt};
        assert.deepEqual(await transaction(folders.rq,rq,rqArgs,{stop:'published'}),{answer:undefined,calls:1});
        const replay=await transaction(folders.rq,rq,rqArgs);
        assert.equal(replay.calls,0);
        assert.equal(replay.answer.status,'EXISTING');
        const input={...common.subjects,signedArbRaw,signedRqRaw:Buffer.from(replay.answer.receipt,'base64')};
        assert.equal(common.createCommonReviewAssembler(policy,pin)(input).subjectSha256,request.SUBJECT);
        assert.deepEqual(await transaction(folders.changed,arb,args,{stop:'staged'}),{answer:undefined,calls:1});
        const altered=fs.readdirSync(folders.changed).find(name=>name.endsWith('-staged.json'));
        assert(altered);
        fs.writeFileSync(path.join(folders.changed,altered),'{}');
        assert.deepEqual(await transaction(folders.changed,arb,args),
            {answer:{status:'REFUSED',reason:'R18_JOURNAL_RECEIPT_INVALID'},calls:0});
        assert(!fs.readdirSync(folders.changed).some(name=>name.endsWith('-receipt.json')));
        assert.deepEqual(await transaction(folders.late,arb,args,{ownerChanges:'whileSigning'}),
            {answer:{status:'REFUSED',reason:'R18_TRANSACTION_OWNER_CHANGED'},calls:1});
        assert.deepEqual(await transaction(folders.late,arb,args),
            {answer:{status:'REFUSED',reason:'R18_JOURNAL_INTENT_WITHOUT_RECEIPT'},calls:0});
        console.log(JSON.stringify({schema:'BKL046_R18_R2_INTEGRATED_CUSTODY_REPLICA_V1',
            rolesInSeparateProcesses:true,journalInSeparateProcesses:true,actualEmitterCalled:true,
            arbDurableStageRecoveredWithoutSigning:true,rqPublishedRecoveredWithoutSigning:true,
            exactRecoveredReceiptsVerifiedByCommon:true,revokedAttestationDeniedRecovery:true,
            revocationAfterSignatureHeld:true,alteredDurableReceiptRefused:true,
            realVaultUsed:false,ownerDecisionFixture:true,windowsServiceStarted:false,
            canonicalRegistryAccessed:false,productionReceiptsIssued:false,nativeAdmissionRequested:false},null,2));
    }finally{
        for(const item of started){
            if(item.child.connected) item.child.disconnect();
            const [code,signal]=await within(item.closed);
            assert.equal(code,0);
            assert.equal(signal,null);
        }
        const target=fs.realpathSync(lab);
        assert.equal(path.dirname(target),root);
        assert(path.basename(target).startsWith('r18-integrated-journal-'));
        fs.rmSync(target,{recursive:true});
    }
}
main().catch(error=>{console.error(error);process.exitCode=1;});