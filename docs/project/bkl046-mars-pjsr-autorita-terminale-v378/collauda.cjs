'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const {openAuthority,operation,plan,image,manifest,canonical}=require('./autorita.cjs');
const {bindClaimStore,directoryIdentity}=require('../BKL046-MARS-PJSR-autorita-v360/consumo.cjs');
const encode=value=>Buffer.from(canonical(value));
const hash=value=>crypto.createHash('sha256').update(value).digest('hex');
const keys=Object.fromEntries(['arb','rq','deployment','operator'].map(role=>[role,crypto.generateKeyPairSync('ed25519')]));
const pub=key=>key.export({type:'spki',format:'der'}).toString('base64');
const sign=(body,role)=>encode({body,signature:crypto.sign(null,encode(body),keys[role].privateKey).toString('base64')});
const launcherSha256='905b454b3ea72f4602924134add2b23f52c7a5115fed90a145d1f018d2f0a6c9';
const profileSha256='7'.repeat(64);
const installed='K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1\\state\\active.json';
const before=fs.readFileSync(installed);

function setup({alterRq=false,sharedRole=false}={}) {
    const now=Date.now();
    const common={operation,host:'DSG-SHARED',launcherSha256,profileSha256,planSha256:plan,pixInsightSha256:image,r4ManifestSha256:manifest};
    const trust={schema:'MARS_PJSR_ROLE_TRUST_V1',...Object.fromEntries(Object.entries(keys).map(([role,pair])=>[role,pub(pair.publicKey)]))};
    if(sharedRole) trust.rq=trust.arb;
    const trustRaw=encode(trust),trustSha256=hash(trustRaw);
    const subjectRaw=encode({schema:'MARS_PJSR_NATIVE_SUBJECT_V2',...common});
    const subjectSha256=hash(subjectRaw);
    const review={schema:'MARS_PJSR_REVIEW_V1',operation,decision:'APPROVED',subjectSha256};
    const arbRaw=sign({...review,role:'ARB'},'arb');
    const rqRaw=sign({...review,role:'RQ',arbSha256:alterRq?'0'.repeat(64):hash(arbRaw)},'rq');
    const request=crypto.randomBytes(16).toString('hex'),nonce=crypto.randomBytes(16).toString('hex');
    const enrollmentRaw=sign({schema:'MARS_PJSR_ENROLLMENT_V2',...common,trustSha256,subjectSha256,
                                arbSha256:hash(arbRaw),rqSha256:hash(rqRaw),operator:trust.operator,
                                request,nonce,notBeforeMs:now-6000,expiresAtMs:now+120000},'deployment');
    const directory=fs.mkdtempSync(path.join(__dirname,'claims-'));
    const claimStore=bindClaimStore(directory,directoryIdentity(directory));
    let live=null,exit=false,terminalRaw=null;
    const config={trustRaw,trustSha256,subjectRaw,subjectSha256,launcherSha256,profileSha256,
                  arbRaw,rqRaw,enrollmentRaw,claimStore,readLease:()=>live,readTerminal:()=>terminalRaw,
                  verifyExit:(request,witness)=>exit&&request.nativeExitSha256==='c'.repeat(64)&&
                      witness.pid===45326&&witness.creationFiletime==='12345678901234567'};
    const reservation=crypto.randomUUID();
    const base={operation,request,nonce,descriptorSha256:plan};
    const acquire={action:'ACQUIRE',...base,reservation:null};
    const lease={operation,reservation,session:2,activeSha256:'8'.repeat(64),originalSha256:'9'.repeat(64)};
    const scope={...base,reservation,session:lease.session,originalSha256:lease.originalSha256};
    const exe='C:\\Program Files\\PixInsight\\bin\\PixInsight.exe';
    const start={action:'START_NATIVE',...scope,profileSha256,activeSha256:lease.activeSha256,sourceSha256:'a'.repeat(64),
                 argv:[exe,'-n','--automation-mode','--no-startup-scripts','--no-startup-check-updates',
                   '-r=O:\\BKL046-MARS-PJSR-ingresso-nativo-v354\\runs\\'+reservation+'\\witness.js']};
    const close={action:'CLOSE_NATURAL',...scope,frameSha256:'b'.repeat(64),startIntentSha256:hash(encode(start)),
                 window:{pid:45326,creationFiletime:'12345678901234567',title:'PixInsight',session:lease.session,
                         hwnd:377997,windowClass:'Native candidate class',exe}};
    const terminalRow={schema:'BKL046_MARS_PJSR_TERMINAL_EVIDENCE_V2',reservation,request,
        frameSha256:close.frameSha256,
        marker:['DSG_BKL046_PJSR_TERMINAL_V2',operation,reservation,request,nonce,close.frameSha256,'OPEN_IMAGES=0'].join(' '),
        transcriptSha256:'d'.repeat(64),imageWindowCount:0,window:Object.fromEntries(
            ['pid','hwnd','session','creationFiletime','windowClass'].map(key=>[key,close.window[key]]))};
    terminalRaw=encode(terminalRow);
    close.terminalEvidenceSha256=hash(terminalRaw);
    const release={action:'RELEASE',...scope,frameSha256:close.frameSha256,nativeExitSha256:'c'.repeat(64),
                   closeRequestSha256:hash(encode(close))};
    return {config,directory,acquire,start,close,release,lease,
            terminalRow,setTerminal:raw=>{terminalRaw=raw;},setLease:value=>{live=value;},setExit:()=>{exit=true;},
            sign:(body,options={})=>sign({schema:'MARS_PJSR_ACTION_V1',enrollmentSha256:hash(enrollmentRaw),
                  requestSha256:hash(encode(body)),notBeforeMs:now-5000,expiresAtMs:now+20000,...options},'operator')};
}
function begin(c) {
    const authority=openAuthority(c.config);
    assert.deepEqual(authority.consume(c.acquire,c.sign(c.acquire)).request,c.acquire);
    c.setLease(c.lease);
    return authority;
}
const tests=[];
function test(name, fn) { fn(); tests.push(name); }
test('ordered_signed_actions',()=>{
    const c=setup(),a=begin(c);
    assert.deepEqual(a.consume(c.start,c.sign(c.start)).request,c.start);
    assert.deepEqual(a.consume(c.close,c.sign(c.close)).request,c.close);
    c.setExit();
    assert.deepEqual(a.consume(c.release,c.sign(c.release)).request,c.release);
    assert.equal(fs.readdirSync(c.directory).length,1);
    c.setLease(null);
    const replay=openAuthority(c.config);
    assert.throws(()=>replay.consume(c.acquire,c.sign(c.acquire)),/MARS_CLAIM_ALREADY_CONSUMED/);
});
test('review_chain',()=>assert.throws(()=>openAuthority(setup({alterRq:true}).config),/PJSR_AUTH_RQ_SCOPE/));
test('distinct_review_keys',()=>assert.throws(()=>openAuthority(setup({sharedRole:true}).config),/PJSR_AUTH_ROLE_INDEPENDENCE/));
test('retained_canonical_reservation',()=>{
    const c=setup(),a=openAuthority(c.config);
    c.setLease({operation:'old-operation'});
    assert.throws(()=>a.consume(c.acquire,c.sign(c.acquire)),/PJSR_AUTH_ACTIVE_RESERVATION/);
    assert.equal(fs.readdirSync(c.directory).length,0);
});
test('signed_request_alteration',()=>{
    const c=setup(),a=begin(c);
    assert.throws(()=>a.consume({...c.start,sourceSha256:'0'.repeat(64)},c.sign(c.start)),/PJSR_AUTH_ACTION_SIGNATURE_SCOPE/);
    assert.throws(()=>a.consume(c.start,c.sign(c.start)),/PJSR_AUTH_FENCED/);
});
test('expired_action',()=>{
    const c=setup(),a=begin(c);
    assert.throws(()=>a.consume(c.start,c.sign(c.start,{expiresAtMs:Date.now()-1})),/PJSR_AUTH_ACTION_EXPIRED/);
});
test('out_of_order_close',()=>{
    const c=setup(),a=begin(c);
    assert.throws(()=>a.consume(c.close,c.sign(c.close)),/PJSR_AUTH_ACTION_SCOPE/);
});
test('authorized_wrong_script_path',()=>{
    const c=setup(),a=begin(c);
    const wrong={...c.start,argv:[...c.start.argv.slice(0,5),'-r=O:\\other.js']};
    assert.throws(()=>a.consume(wrong,c.sign(wrong)),/PJSR_AUTH_START_BOUNDARY/);
});
test('changed_live_record',()=>{
    const c=setup(),a=begin(c);
    a.consume(c.start,c.sign(c.start));
    c.setLease({...c.lease,activeSha256:'0'.repeat(64)});
    assert.throws(()=>a.consume(c.close,c.sign(c.close)),/PJSR_AUTH_LEASE_DRIFT/);
});
test('missing_exit_readback',()=>{
    const c=setup(),a=begin(c);
    a.consume(c.start,c.sign(c.start));
    a.consume(c.close,c.sign(c.close));
    assert.throws(()=>a.consume(c.release,c.sign(c.release)),/PJSR_AUTH_RELEASE_PROOF/);
});
test('missing_terminal_fences',()=>{
    const c=setup(),a=begin(c);
    a.consume(c.start,c.sign(c.start));
    c.setTerminal(null);
    assert.throws(()=>a.consume(c.close,c.sign(c.close)),/MARS_AUTH_BYTES/);
    c.setTerminal(encode(c.terminalRow));
    assert.throws(()=>a.consume(c.close,c.sign(c.close)),/PJSR_AUTH_FENCED/);
});
test('terminal_hash_mismatch',()=>{
    const c=setup(),a=begin(c);
    a.consume(c.start,c.sign(c.start));
    c.setTerminal(encode({...c.terminalRow,imageWindowCount:1}));
    assert.throws(()=>a.consume(c.close,c.sign(c.close)),/PJSR_AUTH_TERMINAL_READBACK/);
});
test('signed_consistent_hash_wrong_terminal_scope',()=>{
    const c=setup(),a=begin(c);
    a.consume(c.start,c.sign(c.start));
    const raw=encode({...c.terminalRow,request:'0'.repeat(32)});
    c.setTerminal(raw);
    const close={...c.close,terminalEvidenceSha256:hash(raw)};
    assert.throws(()=>a.consume(close,c.sign(close)),/PJSR_AUTH_TERMINAL_SCOPE/);
});
test('historical_close_request_rejected',()=>{
    const c=setup(),a=begin(c);
    a.consume(c.start,c.sign(c.start));
    const {terminalEvidenceSha256,...historic}=c.close;
    assert.throws(()=>a.consume(historic,c.sign(historic)),/MARS_AUTH_FIELDS/);
});
test('wrong_ui_profile_even_when_signed',()=>{
    const c=setup(),a=begin(c);
    const wrong={...c.start,profileSha256:'0'.repeat(64)};
    assert.throws(()=>a.consume(wrong,c.sign(wrong)),/PJSR_AUTH_START_BOUNDARY/);
});
test('wrong_profile_subject',()=>{
    const c=setup();
    c.config.profileSha256='0'.repeat(64);
    assert.throws(()=>openAuthority(c.config),/PJSR_AUTH_SUBJECT_SCOPE/);
});
assert(fs.readFileSync(installed).equals(before));
const report={schema:'BKL046_MARS_PJSR_AUTHORITY_FIXTURE_V1',tests,productionKeysUsed:false,
              canonicalUnchanged:true,admissionRequested:false,pixInsightStarted:false};
const reportRaw=Buffer.from(JSON.stringify(report,null,2)+'\n');
fs.writeFileSync(process.argv[2],reportRaw,{flag:'wx',flush:true});
console.log(hash(reportRaw));
