'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const Module=require('node:module');
const {execFileSync}=require('node:child_process');
const {makeBroker,claimFromReceipt,bindRemoteClaim}=require('./broker.cjs');

const root=path.dirname(__dirname);
const authorityTests=path.join(root,'BKL046-MARS-PJSR-autorita-terminale-v378','collauda.cjs');
const source=fs.readFileSync(authorityTests);
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
assert.equal(hash(source),'0e404e681338e80fe63954e80e18f16be162595bb1aa3fdf2cc3f1aed0a6430e');
const fixture=new Module(authorityTests,module);
fixture.filename=authorityTests;
fixture._compile(source.toString('utf8').split('const tests=[];')[0]+'\nmodule.exports={setup,openAuthority,canonical};',authorityTests);
const {setup,openAuthority,canonical}=fixture.exports;
const payload=value=>Buffer.from(canonical(value));
const ledgerPath=path.join(root,'BKL046-MARS-PJSR-custodia-v367','claim_ledger.py');
assert.equal(hash(fs.readFileSync(ledgerPath)),'e63e335d1cc9eb81472ff29bed74ad21530330af1d7eef80648bf51c6aaffe77');
const registry=path.join('K:/','DigitalStarGate','pixinsight-coordination-20261114-r1','state','active.json');
const before=fs.readFileSync(registry);

const runner=[
    'import sys,json','from pathlib import Path','from hashlib import sha256',
    'p=Path(sys.argv[1]); raw=p.read_bytes()',
    'assert sha256(raw).hexdigest()=="e63e335d1cc9eb81472ff29bed74ad21530330af1d7eef80648bf51c6aaffe77"',
    'scope={}; exec(compile(raw,str(p),"exec"),scope); ledger=Path(sys.argv[2])',
    'try: result=scope["bind_ledger"](ledger,scope["identity"](ledger,is_dir=True))(sys.argv[3])',
    'except ValueError as exc: print(json.dumps({"error":str(exc)}))',
    'else: print(json.dumps(result))'
].join('\n');

const pair=crypto.generateKeyPairSync('ed25519');
const publicDer=pair.publicKey.export({type:'spki',format:'der'});
const brokerPublicSha256=hash(publicDer);
const opts={publicDer,brokerPublicSha256};
const random=()=>crypto.randomBytes(16).toString('hex');

function scenario(readLease=()=>null){
    const c=setup();
    const dir=fs.mkdtempSync(path.join(__dirname,'ledger-'));
    const claim={operation:c.acquire.operation,sessionNonce:c.acquire.nonce,
        enrollmentSha256:hash(c.config.enrollmentRaw),subjectSha256:c.config.subjectSha256};
    function consumeMarker(nonce){
        const result=JSON.parse(execFileSync(process.argv[2],['-I','-S','-B','-c',runner,ledgerPath,dir,nonce],
            {maxBuffer:8192,timeout:5000}));
        if(result.error)throw Error(result.error);
        return result;
    }
    const server=()=>makeBroker({authorityConfig:c.config,readLease,consumeMarker,
                                  privateKey:pair.privateKey,brokerPublicSha256});
    let action=c.sign(c.acquire);
    return {c,dir,server,packet:()=>({request:c.acquire,permitRaw:action,challenge:random()}),
            claim:()=>({...claim,operatorGrantSha256:hash(action)}),
            expire(){action=c.sign(c.acquire,{expiresAtMs:Date.now()-1});}};
}

const checks=[];
function test(name,fn){fn();checks.push(name);}
test('broker_and_operator_both_verify_acquire',()=>{
    const s=scenario(),packet=s.packet(),receiptRaw=s.server()(packet);
    const claimStore=claimFromReceipt({receiptRaw,challenge:packet.challenge,...opts});
    const client=openAuthority({...s.c.config,claimStore});
    const accepted=client.consume(packet.request,packet.permitRaw);
    assert.deepEqual(accepted.request,s.c.acquire);
    assert.throws(()=>claimStore.claim(s.claim()),/PJSR_BROKER_RECEIPT_ALREADY_USED/);
    assert.equal(fs.readdirSync(s.dir).length,1);
});
test('occupied_registry_leaves_no_claim',()=>{
    const s=scenario(()=>JSON.parse(fs.readFileSync(registry)));
    assert.throws(()=>s.server()(s.packet()),/PJSR_AUTH_ACTIVE_RESERVATION/);
    assert.equal(fs.readdirSync(s.dir).length,0);
});
test('expired_operator_permit_leaves_no_claim',()=>{
    const s=scenario();s.expire();
    assert.throws(()=>s.server()(s.packet()),/PJSR_AUTH_ACTION_EXPIRED/);
    assert.equal(fs.readdirSync(s.dir).length,0);
});
test('lost_reply_burns_nonce_across_new_authority',()=>{
    const s=scenario();
    s.server()(s.packet());
    assert.throws(()=>s.server()(s.packet()),/PJSR_LEDGER_ALREADY_CONSUMED/);
    assert.equal(fs.readdirSync(s.dir).length,1);
});
test('changed_receipt_is_rejected',()=>{
    const s=scenario(),packet=s.packet();
    const altered=JSON.parse(s.server()(packet));
    altered.body.markerIdentity='1:2:3';
    assert.throws(()=>claimFromReceipt({receiptRaw:payload(altered),challenge:packet.challenge,...opts}),
        /PJSR_BROKER_RECEIPT_SIGNATURE/);
});
test('receipt_cannot_switch_challenges_or_keys',()=>{
    const s=scenario(),packet=s.packet(),receiptRaw=s.server()(packet);
    assert.throws(()=>claimFromReceipt({receiptRaw,challenge:random(),...opts}),/PJSR_BROKER_RECEIPT_SCOPE/);
    const forged=crypto.generateKeyPairSync('ed25519').publicKey.export({type:'spki',format:'der'});
    assert.throws(()=>claimFromReceipt({receiptRaw,challenge:packet.challenge,publicDer:forged,brokerPublicSha256}),
        /PJSR_BROKER_RECEIPT_CONFIGURATION/);
});
test('already_signed_receipt_cannot_outlive_deadline',()=>{
    const s=scenario(),packet=s.packet();
    const body=JSON.parse(s.server()(packet)).body;
    body.issuedAtMs=Date.now()-5000;body.expiresAtMs=Date.now()-1;
    const receiptRaw=payload({body,signature:crypto.sign(null,payload(body),pair.privateKey).toString('base64')});
    const claims=claimFromReceipt({receiptRaw,challenge:packet.challenge,...opts});
    assert.throws(()=>claims.claim(s.claim()),/PJSR_BROKER_RECEIPT_EXPIRED/);
});
async function remote(){
    const s=scenario();
    let sends=0;
    async function exchange(raw){
        sends++;
        const row=JSON.parse(raw);
        assert.equal(row.operatorPid,process.pid);
        return s.server()({request:row.request,permitRaw:Buffer.from(row.permit,'base64'),challenge:row.challenge});
    }
    const remote=bindRemoteClaim({exchange,...opts});
    const p=s.packet();
    await remote.prepare(p.request,p.permitRaw);
    const client=openAuthority({...s.c.config,claimStore:remote});
    assert.deepEqual(client.consume(p.request,p.permitRaw).request,p.request);
    await assert.rejects(remote.prepare(p.request,p.permitRaw),/PJSR_BROKER_CLIENT_FENCED/);
    assert.equal(sends,1);
    const fresh=bindRemoteClaim({exchange,...opts});
    await assert.rejects(fresh.prepare(p.request,p.permitRaw),/PJSR_LEDGER_ALREADY_CONSUMED/);
    assert.equal(sends,2);
    checks.push('remote_client_no_local_claim','remote_client_no_retry','remotely_consumed_nonce_stays_rejected');
    assert(fs.readFileSync(registry).equals(before));
const row={schema:'BKL046_MARS_PJSR_SIGNED_CLAIM_BROKER_FIXTURE_V1',checks,realNtfsMarker:true,
    ephemeralBrokerKey:true,configuredServiceInstalled:false,canonicalUnchanged:true,pixInsightStarted:false};
const report=Buffer.from(JSON.stringify(row,null,2)+'\n');
fs.writeFileSync(process.argv[3],report,{flag:'wx',flush:true});
console.log(hash(report));
}
remote().catch(error=>{console.error(error);process.exitCode=1;});
