'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const Module=require('node:module');

const ROOT=path.dirname(__dirname);
const protocol='BKL046_MARS_PARENT_AUTHORITY_PIPE_V1';
const operation='BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001';
const limit=8192;
const pin=/^[a-f0-9]{64}$/;
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const file=path.join(ROOT,'BKL046-MARS-roundtrip-operatore-node-v1','canale.cjs');
const source=fs.readFileSync(file);
if(hash(source)!=='8e096e0b80f9036657efc24199461fd454fc2959abd439919e5fbaeddc21c412')
    throw Error('PJSR_CHANNEL_TRANSPORT_PIN');
const bundled=new Module(file,module);
bundled.filename=file;
bundled._compile(source.toString('utf8'),file);
const {attach}=bundled.exports;
const fileAuthority=path.join(ROOT,'BKL046-MARS-PJSR-autorita-terminale-v378','autorita.cjs');
const sourceAuthority=fs.readFileSync(fileAuthority);
if(hash(sourceAuthority)!=='433977a098e0e73ac41360d2e5a51652396c3c20698c2faba59d585208676502')
    throw Error('PJSR_CHANNEL_AUTHORITY_PIN');
const authorityModule=new Module(fileAuthority,module);
authorityModule.filename=fileAuthority;
authorityModule._compile(sourceAuthority.toString('utf8'),fileAuthority);
const {canonical}=authorityModule.exports;
const bytes=value=>Buffer.from(canonical(value));

function recordExit(body,binding,close,start) {
    if(!body||Object.keys(body).sort().join(',')!==
       'closeIntentSha256,exit,frameSha256,nativeExitSha256,scope,sourceSha256,startIntentSha256,terminalEvidenceSha256')
        throw Error('PJSR_CHANNEL_OUTCOME_FIELDS');
    const {nativeExitSha256,...record}=body;
    const {scope,exit}=record;
    if(![nativeExitSha256,record.closeIntentSha256,record.frameSha256,record.sourceSha256,
         record.startIntentSha256,record.terminalEvidenceSha256].every(p=>typeof p==='string'&&pin.test(p))||
       hash(bytes(record))!==nativeExitSha256||canonical(scope)!==canonical(binding)||
       record.frameSha256!==close.frameSha256||record.sourceSha256!==start.sourceSha256||
       record.startIntentSha256!==close.startIntentSha256||
       record.terminalEvidenceSha256!==close.terminalEvidenceSha256||
       canonical(exit)!==canonical({pid:close.window.pid,creationFiletime:close.window.creationFiletime,exitCode:0,windowGone:true}))
        throw Error('PJSR_CHANNEL_OUTCOME_BINDING');
    return bytes(body);
}

function bindChannel(child,{binding,guard,authority,issuePermit}) {
    const expected=JSON.parse(canonical(binding));
    if(expected.operation!==operation||typeof guard!=='function'||typeof issuePermit!=='function'||
       typeof authority?.consume!=='function')
        throw Error('PJSR_CHANNEL_CONFIG');
    let seq=0, failed=false,start=null,close=null,outcome=null;
    async function answer(raw) {
        try {
            if(failed||outcome!==null||!Buffer.isBuffer(raw)||!raw.length||raw.length>=limit)
                throw Error('PJSR_CHANNEL_FENCED');
            const incoming=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
            if(!Buffer.from(JSON.stringify(incoming)).equals(raw)||
               Object.keys(incoming).join(',')!=='protocol,sequence,verb,reservation,body'||
               incoming.protocol!==protocol||incoming.sequence!==seq+1||
               incoming.reservation!==expected.reservation||guard()!==true)
                throw Error('PJSR_CHANNEL_CORRELATION');
            const {sequence,verb,body}=incoming;
            seq=sequence;
            let result;
            if(verb==='OUTCOME'&&close!==null) {
                outcome=recordExit(body,expected,close,start);
                result=true;
            } else {
                const expectedVerb=start===null?'START_NATIVE':'CLOSE_NATURAL';
                if(verb!==expectedVerb||close!==null||body?.action!==verb||
                   Object.keys(expected).some(key=>body[key]!==expected[key]))
                    throw Error('PJSR_CHANNEL_PHASE');
                const request=JSON.parse(canonical(body));
                const permitRaw=await issuePermit(Object.freeze(JSON.parse(canonical(request))));
                if(guard()!==true) throw Error('PJSR_CHANNEL_LEASE_DRIFT');
                result=authority.consume(request,permitRaw);
                if(canonical(result.request)!==canonical(request)||!Number.isSafeInteger(result.expiresUtcMs))
                    throw Error('PJSR_CHANNEL_PERMIT_REPLY');
                if(verb==='START_NATIVE') start=request;
                else close=request;
            }
            if(guard()!==true) throw Error('PJSR_CHANNEL_LEASE_DRIFT');
            return {protocol,sequence,verb,requestSha256:hash(raw),result,error:null};
        } catch(error) {
            failed=true;
            throw error;
        }
    }
    const broken=attach(child,answer);
    return Object.freeze({
        outcome(){
            if(failed||broken()||outcome===null||child.exitCode!==0||child.signalCode!==null)
                throw Error('PJSR_CHANNEL_OUTCOME_UNAVAILABLE');
            return {body:JSON.parse(outcome),closeRequestSha256:hash(bytes(close))};
        }
    });
}

module.exports={bindChannel,recordExit};
