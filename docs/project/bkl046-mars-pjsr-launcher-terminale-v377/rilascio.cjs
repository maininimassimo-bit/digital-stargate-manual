'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const Module=require('node:module');

const root=path.dirname(__dirname);
const operation='BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001';
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const pin=/^[a-f0-9]{64}$/;
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
function load(relative,expected) {
    const file=path.join(root,relative);
    const raw=fs.readFileSync(file);
    if(hash(raw)!==expected) throw Error('PJSR_RELEASE_DEPENDENCY');
    const local=new Module(file,module);
    local.filename=file;
    local._compile(raw.toString('utf8'),file);
    return local.exports;
}
const {stableFile}=load('BKL046-MARS-roundtrip-operatore-node-v1/canonico.cjs',
    'e63d5604d7d7ab1e14dbd67ee4af3c30fdbbb4295480e904d158e99b43c8ea7e');
const {canonical}=load('BKL046-MARS-PJSR-autorita-v360/autorita.cjs',
    'f2fb536930e021641864aa06259e29ec4be41bb8e164b6a44800cba4950f2271');
const encoded=value=>Buffer.from(canonical(value));

function need(condition,code) {
    if(!condition) throw Error(code);
}
function dirId(directory) {
    const row=fs.lstatSync(directory,{bigint:true});
    need(row.isDirectory()&&!row.isSymbolicLink()&&
         path.normalize(directory).toLowerCase()===fs.realpathSync.native(directory).toLowerCase(),
         'PJSR_RELEASE_DIRECTORY_TYPE');
    return [row.dev,row.ino,row.birthtimeNs].join(':');
}

function bindEvidence(folder,binding) {
    need(binding.operation===operation&&uuid.test(binding.reservation)&&path.isAbsolute(folder)&&
         path.basename(folder)===binding.reservation,'PJSR_RELEASE_EVIDENCE_SCOPE');
    const existingDirId=dirId(folder);
    const expected=JSON.parse(canonical(binding));
    const read=(name,limit=8192)=>stableFile(path.join(folder,name),limit);
    return function verify(candidate,lease) {
        need(dirId(folder)===existingDirId,'PJSR_RELEASE_DIRECTORY_DRIFT');
        const {body,closeRequestSha256}=candidate;
        const {nativeExitSha256,...exit}=body;
        const rawExit=read('native-exit.json');
        need(pin.test(nativeExitSha256)&&hash(rawExit)===nativeExitSha256&&rawExit.equals(encoded(exit))&&
             canonical(exit.scope)===canonical(expected)&&exit.exit.exitCode===0&&exit.exit.windowGone===true,
             'PJSR_RELEASE_EXIT_READBACK');
        const startRaw=read('start-intent.json');
        const start=JSON.parse(startRaw);
        need(startRaw.equals(encoded(start))&&hash(startRaw)===exit.startIntentSha256&&
             start.action==='START_NATIVE'&&start.sourceSha256===exit.sourceSha256&&
             start.originalSha256===lease.originalSha256&&start.activeSha256===lease.activeSha256&&
             Object.keys(expected).every(key=>start[key]===expected[key]),'PJSR_RELEASE_START_READBACK');
        const artifact=read('witness.js',65536);
        need(hash(artifact)===start.sourceSha256,'PJSR_RELEASE_SOURCE_READBACK');
        const closeRaw=read('close-intent.json');
        const close=JSON.parse(closeRaw);
        const terminalRaw=read('terminal-evidence.json');
        const terminal=JSON.parse(terminalRaw);
        const marker=['DSG_BKL046_PJSR_TERMINAL_V2',operation,expected.reservation,expected.request,
                      expected.nonce,exit.frameSha256,'OPEN_IMAGES=0'].join(' ');
        const windowIdentity=Object.fromEntries(['pid','hwnd','session','creationFiletime','windowClass']
            .map(key=>[key,close.window[key]]));
        const wantedTerminal={schema:'BKL046_MARS_PJSR_TERMINAL_EVIDENCE_V2',reservation:expected.reservation,
                              request:expected.request,frameSha256:exit.frameSha256,marker,
                              transcriptSha256:terminal.transcriptSha256,imageWindowCount:0,window:windowIdentity};
        need(pin.test(exit.terminalEvidenceSha256)&&pin.test(terminal.transcriptSha256)&&
             terminalRaw.equals(encoded(wantedTerminal))&&hash(terminalRaw)===exit.terminalEvidenceSha256,
             'PJSR_RELEASE_TERMINAL_READBACK');
        const wanted={schema:'BKL046_PJSR_CLOSE_INTENT_V2',operation,reservation:expected.reservation,
                      request:expected.request,session:expected.session,activeSha256:lease.activeSha256,
                      originalSha256:lease.originalSha256,frameSha256:exit.frameSha256,
                      terminalEvidenceSha256:exit.terminalEvidenceSha256,window:close.window};
        need(closeRaw.equals(Buffer.concat([encoded(wanted),Buffer.from('\n')]))&&
             hash(closeRaw)===exit.closeIntentSha256&&close.window.pid===exit.exit.pid&&
             close.window.creationFiletime===exit.exit.creationFiletime&&close.window.session===expected.session,
             'PJSR_RELEASE_CLOSE_READBACK');
        const closeRequest={action:'CLOSE_NATURAL',...expected,frameSha256:exit.frameSha256,
                            terminalEvidenceSha256:exit.terminalEvidenceSha256,
                            window:close.window,startIntentSha256:exit.startIntentSha256,
                            originalSha256:lease.originalSha256};
        need(hash(encoded(closeRequest))===closeRequestSha256&&dirId(folder)===existingDirId,
             'PJSR_RELEASE_CLOSE_REQUEST');
        return Object.freeze({action:'RELEASE',...expected,frameSha256:exit.frameSha256,nativeExitSha256,
                               originalSha256:lease.originalSha256,closeRequestSha256});
    };
}

async function waitGuardianExit(done,milliseconds=8000){
    let timer;
    try{
        return await Promise.race([done,new Promise((_,reject)=>{
            timer=setTimeout(()=>reject(Error('PJSR_RELEASE_GUARDIAN_EXIT_UNCONFIRMED')),milliseconds);
        })]);
    }finally{clearTimeout(timer);}
}

async function releaseAfterEvidence({guardian,parent,lease,candidate,readLease,verifyEvidence,authority,issuePermit}) {
    need(parent.exitCode===0&&parent.signalCode===null,'PJSR_RELEASE_PARENT_EXIT');
    need(canonical(readLease())===canonical(lease),'PJSR_RELEASE_LEASE_DRIFT');
    const proposal=verifyEvidence(candidate,lease);
    const permit=await issuePermit(Object.freeze({...proposal}));
    need(canonical(readLease())===canonical(lease),'PJSR_RELEASE_LEASE_DRIFT');
    const verified=authority.consume(proposal,permit);
    need(canonical(verifyEvidence(candidate,lease))===canonical(proposal)&&canonical(verified.request)===canonical(proposal)&&
         canonical(readLease())===canonical(lease)&&Date.now()<verified.expiresUtcMs,
         'PJSR_RELEASE_ACTION_FENCED');
    // The operator owns the guardian. A lost response is ambiguous and must never cause a retry.
    guardian.send({command:'RELEASE'});
    const answer=await guardian.receive('LEASE_RELEASED');
    const completed=await waitGuardianExit(guardian.done);
    need(answer.status==='LEASE_RELEASED'&&completed.code===0&&completed.signal===null,'PJSR_RELEASE_GUARDIAN');
    const receipt=guardian.readReleased();
    const row=JSON.parse(receipt);
    const records=guardian.readRecords();
    const acquired=JSON.parse(records.acquired);
    need(row.operation===operation&&row.reservation===lease.reservation&&row.milestone==='BKL-046'&&
         row.parentExitCode===0&&hash(records.acquired)===lease.activeSha256&&
         hash(records.original)===lease.originalSha256&&
         Object.keys(acquired).every(key=>row[key]===acquired[key])&&
         (records.active===null||JSON.parse(records.active).reservation!==lease.reservation),'PJSR_RELEASE_RECEIPT');
    return Object.freeze({reservation:row.reservation,releaseSha256:hash(receipt)});
}

module.exports={bindEvidence,releaseAfterEvidence,waitGuardianExit};
