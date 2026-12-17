'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const {bindEvidence}=require('./rilascio.cjs');
const {canonical}=require('../BKL046-MARS-PJSR-autorita-v360/autorita.cjs');
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const bytes=value=>Buffer.from(canonical(value));
const tmp=fs.mkdtempSync(path.join(__dirname,'fixture-'));
const binding={operation:'BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001',reservation:crypto.randomUUID(),
               request:'c'.repeat(32),nonce:'d'.repeat(32),session:2,descriptorSha256:'c'.repeat(64)};
const lease={...binding,activeSha256:'a'.repeat(64),originalSha256:'b'.repeat(64)};
const frameSha256='f'.repeat(64);
const window={pid:234,hwnd:9001,session:2,creationFiletime:'1234',windowClass:'Fixture'};
const base=path.join(tmp,binding.reservation);
fs.mkdirSync(base);
const put=(name,raw)=>fs.writeFileSync(path.join(base,name),raw);
const checks=[];
try {
    const script=Buffer.from('isolated script fixture');
    put('witness.js',script);
    const start={action:'START_NATIVE',...binding,activeSha256:lease.activeSha256,
                 originalSha256:lease.originalSha256,sourceSha256:hash(script)};
    const startRaw=bytes(start);
    put('start-intent.json',startRaw);
    const marker=['DSG_BKL046_PJSR_TERMINAL_V2',binding.operation,binding.reservation,binding.request,
                  binding.nonce,frameSha256,'OPEN_IMAGES=0'].join(' ');
    const proof={schema:'BKL046_MARS_PJSR_TERMINAL_EVIDENCE_V2',reservation:binding.reservation,
                 request:binding.request,frameSha256,marker,transcriptSha256:'b'.repeat(64),
                 imageWindowCount:0,window};
    const verify=bindEvidence(base,binding);
    function fixture(row,mode) {
        const terminalRaw=bytes(row);
        const terminalEvidenceSha256=hash(terminalRaw);
        put('terminal-evidence.json',terminalRaw);
        const close={schema:mode==='historical'?'BKL046_PJSR_CLOSE_INTENT_V1':'BKL046_PJSR_CLOSE_INTENT_V2',
            operation:binding.operation,reservation:binding.reservation,request:binding.request,
            session:binding.session,originalSha256:lease.originalSha256,activeSha256:lease.activeSha256,
            frameSha256,terminalEvidenceSha256,window};
        const closeRaw=Buffer.concat([bytes(close),Buffer.from('\n')]);
        put('close-intent.json',closeRaw);
        const body={scope:binding,exit:{pid:window.pid,creationFiletime:window.creationFiletime,exitCode:0,
              windowGone:true},frameSha256,sourceSha256:hash(script),startIntentSha256:hash(startRaw),
              terminalEvidenceSha256,closeIntentSha256:hash(closeRaw)};
        const rawExit=bytes(body);
        put('native-exit.json',rawExit);
        const request={action:'CLOSE_NATURAL',...binding,frameSha256,terminalEvidenceSha256,window,
                       startIntentSha256:body.startIntentSha256,originalSha256:lease.originalSha256};
        return {body:{...body,nativeExitSha256:hash(rawExit)},closeRequestSha256:hash(bytes(request))};
    }
    const candidate=fixture(proof);
    assert.equal(verify(candidate,lease).action,'RELEASE');
    checks.push('valid');
    fs.appendFileSync(path.join(base,'terminal-evidence.json'),' ');
    assert.throws(()=>verify(candidate,lease),/PJSR_RELEASE_TERMINAL_READBACK/);
    checks.push('altered');
    for(const [name,row] of [['wrongRequest',{...proof,request:'0'.repeat(32)}],
                             ['wrongMarker',{...proof,marker:marker.replace('OPEN_IMAGES=0','OPEN_IMAGES=1')}],
                             ['wrongWindow',{...proof,window:{...window,hwnd:9002}}]]) {
        assert.throws(()=>verify(fixture(row),lease),/PJSR_RELEASE_TERMINAL_READBACK/);
        checks.push(name);
    }
    assert.throws(()=>verify(fixture(proof,'historical'),lease),/PJSR_RELEASE_CLOSE_READBACK/);
    checks.push('historical');
} finally {fs.rmSync(tmp,{force:true,recursive:true});}
process.stdout.write(JSON.stringify({checks,simulatedReceipts:true,releaseSent:false}));