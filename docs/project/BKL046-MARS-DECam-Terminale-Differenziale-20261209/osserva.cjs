'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const OP='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const SHA=/^[a-f0-9]{64}$/;
const NONCE=/^[a-f0-9]{32}$/;
const UUID=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const digest=value=>crypto.createHash('sha256').update(value).digest('hex');

function canonical(value){
    if(Array.isArray(value)) return '['+value.map(canonical).join(',')+']';
    if(value&&typeof value==='object') return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
    return JSON.stringify(value);
}

function need(ok,error){if(!ok) throw Error(error);}
function key(info){return [info.dev,info.ino,info.birthtimeNs,info.size,info.mtimeNs].map(String).join(':');}
function normalized(file){return path.normalize(file).toLowerCase();}

function observeClose({root,scope,verifiedStart,verifyOriginal,leaseStillLive,captureImageSha256}){
    need(/^O:[\\/]/i.test(root)&&UUID.test(scope.reservation)&&scope.operation===OP&&
         scope.reservation===verifiedStart.reservation&&scope.session===verifiedStart.session&&
         scope.originalParentPid===verifiedStart.originalParentPid&&verifiedStart.startPermitConsumed===true&&
         Number.isSafeInteger(scope.originalParentPid)&&scope.originalParentPid>0&&
         SHA.test(verifiedStart.bindingSha256)&&SHA.test(captureImageSha256),'DECAM_CLOSE_OBS_SCOPE');
    const directory=path.join(root,scope.reservation);
    function dirPin(){
        const info=fs.lstatSync(directory,{bigint:true});
        need(info.isDirectory()&&!info.isSymbolicLink()&&normalized(fs.realpathSync.native(directory))===normalized(directory),
             'DECAM_CLOSE_OBS_DIRECTORY');
        return key(info);
    }
    const before=dirPin();
    function read(name,max){
        const full=path.join(directory,name);
        const info=fs.lstatSync(full,{bigint:true});
        need(info.isFile()&&!info.isSymbolicLink()&&info.nlink===1n&&0n<info.size&&info.size<=BigInt(max),
             'DECAM_CLOSE_OBS_FILE');
        const fd=fs.openSync(full,'r');
        try{
            need(key(info)===key(fs.fstatSync(fd,{bigint:true})),'DECAM_CLOSE_OBS_FILE_REPLACED');
            const value=fs.readFileSync(fd);
            need(BigInt(value.length)===info.size&&key(info)===key(fs.fstatSync(fd,{bigint:true}))&&
                 key(info)===key(fs.lstatSync(full,{bigint:true})),'DECAM_CLOSE_OBS_FILE_DRIFT');
            return value;
        }finally{fs.closeSync(fd);}
    }
    need(leaseStillLive(scope)===true,'DECAM_CLOSE_OBS_LEASE');
    const terminalRaw=read('decam-terminal.json',16384);
    const frame=read('decam-terminal-frame.png',16*1024*1024);
    const witnessRaw=read('decam-close-prepared.json',4096);
    const terminal=JSON.parse(terminalRaw), witness=JSON.parse(witnessRaw);
    need(terminalRaw.equals(Buffer.from(canonical(terminal)))&&
         terminal.schema==='BKL046_DECAM_DIFFERENTIAL_TERMINAL_V1'&&terminal.slot===221&&
         terminal.operation===OP&&terminal.reservation===scope.reservation&&
         terminal.session===scope.session&&terminal.request===scope.request&&
         /^[A-Za-z0-9_-]{1,128}$/.test(terminal.request)&&terminal.bindingSha256===verifiedStart.bindingSha256&&
         terminal.descriptorSha256===scope.descriptorSha256&&SHA.test(terminal.descriptorSha256)&&
         terminal.nonce===scope.nonce&&NONCE.test(terminal.nonce)&&
         Buffer.from('89504e470d0a1a0a','hex').equals(frame.subarray(0,8)),'DECAM_CLOSE_OBS_TERMINAL');
    const arms=['original','gradientOnly','gradientAndSources'];
    need(Array.isArray(terminal.stages)&&terminal.stages.length>0&&terminal.stages.length<=arms.length&&
         terminal.stages.every((stage,i)=>stage.arm===arms[i]&&stage.sequence===i+1&&SHA.test(stage.frameSha256)&&
             (stage.outcome==='MODEL_READ_BACK'||(i===terminal.stages.length-1&&stage.outcome==='NATIVE_CAUSE_UNPROVEN')))&&
         terminal.outcome===terminal.stages.at(-1).outcome&&
         (terminal.stages.length===arms.length||terminal.outcome==='NATIVE_CAUSE_UNPROVEN'),
         'DECAM_CLOSE_OBS_STAGES');
    for(const [index,stage] of terminal.stages.entries()){
        const prefix='stage-'+(index+1);
        need(digest(read(prefix+'-request.json',65536))===stage.requestSha256&&
             digest(read(prefix+'-reply.json',65536))===stage.replySha256,'DECAM_CLOSE_OBS_STAGE_DRIFT');
    }
    const expected={schema:'BKL046_DECAM_CLOSE_PREPARED_V1',action:'CLOSE_NATURAL',operation:OP,
        reservation:scope.reservation,request:terminal.request,nonce:terminal.nonce,slot:221,
        descriptorSha256:terminal.descriptorSha256,bindingSha256:verifiedStart.bindingSha256,
        terminalSha256:digest(terminalRaw),frameSha256:digest(frame),pid:witness.pid,hwnd:witness.hwnd,
        session:scope.session,creationFiletime:witness.creationFiletime,originalParentPid:scope.originalParentPid,
        imageSha256:captureImageSha256,frameBytes:frame.length,terminalBytes:terminalRaw.length};
    need(witnessRaw.equals(Buffer.from(canonical(expected)))&&
         [expected.pid,expected.hwnd].every(v=>Number.isSafeInteger(v)&&v>0)&&
         /^[1-9][0-9]{0,19}$/.test(expected.creationFiletime)&&verifyOriginal(Object.freeze({...expected}))===true,
         'DECAM_CLOSE_OBS_WINDOW');
    need(witnessRaw.equals(read('decam-close-prepared.json',4096))&&
         terminalRaw.equals(read('decam-terminal.json',16384))&&
         frame.equals(read('decam-terminal-frame.png',16*1024*1024))&&dirPin()===before&&leaseStillLive(scope)===true,
         'DECAM_CLOSE_OBS_FINAL_FENCE');
    return Object.freeze({...expected,originalHandleVerified:true,startPermitConsumed:true});
}

module.exports={observeClose};
