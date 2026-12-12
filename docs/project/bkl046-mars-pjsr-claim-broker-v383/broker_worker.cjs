'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const Module=require('node:module');
const {execFileSync}=require('node:child_process');

const root=path.dirname(__dirname);
const registered='C:\\Program Files\\DSG-MARS-PJSR-1719-Control';
const policyName='worker-config.json';
const pins={
    broker:['BKL046-MARS-PJSR-claim-broker-v383/broker.cjs','e99dd7c30076982df7cb943aff2ea29e2edf74b349735cf921b83854e2fed1bb'],
    key:['BKL046-MARS-PJSR-chiave-servizio-v370/chiave.cjs','04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5'],
    authority:['BKL046-MARS-PJSR-autorita-terminale-v378/autorita.cjs','433977a098e0e73ac41360d2e5a51652396c3c20698c2faba59d585208676502'],
    ledger:['BKL046-MARS-PJSR-custodia-v367/claim_ledger.py','e63e335d1cc9eb81472ff29bed74ad21530330af1d7eef80648bf51c6aaffe77']
};
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const hex=/^[a-f0-9]{64}$/;
function need(ok,reason){if(!ok)throw Error(reason);}
function stableFile(file,limit){
    const first=fs.lstatSync(file,{bigint:true});
    const same=(a,b)=>['dev','ino','size','mtimeNs','birthtimeNs','nlink'].every(k=>a[k]===b[k]);
    need(first.isFile()&&!first.isSymbolicLink()&&first.nlink===1n&&first.size>0n&&
         first.size<=BigInt(limit)&&fs.realpathSync.native(file).toLowerCase()===path.normalize(file).toLowerCase(),
         'PJSR_WORKER_FILE_TYPE');
    const handle=fs.openSync(file,'r');
    try{
        need(same(fs.fstatSync(handle,{bigint:true}),first),'PJSR_WORKER_FILE_DRIFT');
        const raw=fs.readFileSync(handle);
        need(BigInt(raw.length)===first.size&&same(fs.fstatSync(handle,{bigint:true}),first)&&
             same(fs.lstatSync(file,{bigint:true}),first),'PJSR_WORKER_FILE_DRIFT');
        return raw;
    }finally{fs.closeSync(handle);}
}
function pinned(name){
    const [relative,wanted]=pins[name];
    const file=path.join(root,relative);
    const raw=stableFile(file,65536);
    need(hash(raw)===wanted,'PJSR_WORKER_SOURCE_PIN');
    return {file,raw};
}
function load(name){
    const {file,raw}=pinned(name);
    const m=new Module(file,module);
    m.filename=file;
    m._compile(raw.toString('utf8'),file);
    return m.exports;
}
const {canonical}=load('authority');
const exact=value=>Buffer.from(canonical(value));

function acceptPacket(raw,peerPid){
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=4096&&Number.isSafeInteger(peerPid)&&peerPid>0,
         'PJSR_WORKER_INPUT_SCOPE');
    const value=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
    need(exact(value).equals(raw)&&Object.keys(value).sort().join(',')==='challenge,operatorPid,permit,request'&&
         peerPid===value.operatorPid&&value.request?.action==='ACQUIRE'&&
         /^[a-f0-9]{32}$/.test(value.challenge)&&typeof value.permit==='string','PJSR_WORKER_PACKET_SCOPE');
    const permit=Buffer.from(value.permit,'base64');
    need(permit.length>0&&permit.toString('base64')===value.permit,'PJSR_WORKER_PACKET_PERMIT');
    return {request:value.request,permitRaw:permit,challenge:value.challenge};
}

function production(policyPin){
    need(root.toLowerCase()===registered.toLowerCase()&&hex.test(policyPin),'PJSR_WORKER_LOCATION');
    const read=(name,n=65536)=>stableFile(path.join(root,name),n);
    const policyRaw=read(policyName,8192);
    need(hash(policyRaw)===policyPin,'PJSR_WORKER_POLICY_PIN');
    const p=JSON.parse(policyRaw);
    for(const k of ['nodeSha256','trustSha256','subjectSha256','launcherSha256','profileSha256','brokerPublicSha256','keyBlobSha256']){
        need(typeof p[k]==='string'&&hex.test(p[k]),'PJSR_WORKER_POLICY');
    }
    need(hash(read('profile.json'))===p.profileSha256,'PJSR_WORKER_PROFILE_PIN');
    const {bindKeyCustody}=load('key');
    const {makeBroker}=load('broker');
    const {file,raw}=pinned('ledger');
    const ledger=path.join(root,'claims');
    const marker=[
        'import sys,json','from pathlib import Path',
        'file=Path(sys.argv[1]); state={}; exec(compile(bytes.fromhex(sys.argv[2]),str(file),"exec"),state)',
        'directory=Path(sys.argv[3]); identity=tuple(map(int,sys.argv[4].split(":")))',
        'print(json.dumps(state["bind_ledger"](directory,identity)(sys.argv[5])))'
    ].join('\n');
    need(typeof p.claimDirectoryIdentity==='string'&&/^\d+:\d+:\d+$/.test(p.claimDirectoryIdentity),
         'PJSR_WORKER_LEDGER_PIN');
    const custody=bindKeyCustody({python:p.python,sid:p.serviceSid,publicKeySha256:p.brokerPublicSha256});
    const key=custody.open(read('broker-key.dpapi',32768),p.keyBlobSha256);
    return makeBroker({
        authorityConfig:{trustRaw:read('trust.json'),subjectRaw:read('subject.json'),
            arbRaw:read('arb.json'),rqRaw:read('rq.json'),enrollmentRaw:read('enrollment.json'),
            trustSha256:p.trustSha256,subjectSha256:p.subjectSha256,launcherSha256:p.launcherSha256,profileSha256:p.profileSha256},
        privateKey:key,brokerPublicSha256:p.brokerPublicSha256,
        readLease(){
            const state=path.join('K:/','DigitalStarGate','pixinsight-coordination-20261114-r1','state');
            function assertDirectory(){
                const lower=fs.lstatSync(state,{bigint:true});
                need(lower.isDirectory()&&!lower.isSymbolicLink()&&
                     fs.realpathSync.native(state).toLowerCase()===state.toLowerCase()&&
                     [lower.dev,lower.ino,lower.birthtimeNs].join(':')===p.registryDirectoryIdentity,
                     'PJSR_WORKER_REGISTRY_IDENTITY');
            }
            assertDirectory();
            let active=null;
            try{fs.lstatSync(path.join(state,'active.json'));active={occupied:true};}
            catch(error){if(error.code!=='ENOENT')throw error;}
            assertDirectory();
            return active;
        },
        consumeMarker(nonce){
            return JSON.parse(execFileSync(p.python,['-I','-S','-B','-c',marker,
                file,raw.toString('hex'),ledger,p.claimDirectoryIdentity,nonce],{timeout:4000,maxBuffer:16384,windowsHide:true}));
        }
    });
}

function main(peerPid,policyPin){
    // Production accepts only the schema and the PID already checked by the pipe host.
    const raw=fs.readFileSync(0);
    const packet=acceptPacket(raw,peerPid);
    const reply=production(policyPin)(packet);
    fs.writeFileSync(1,reply);
}
module.exports={acceptPacket,main};
