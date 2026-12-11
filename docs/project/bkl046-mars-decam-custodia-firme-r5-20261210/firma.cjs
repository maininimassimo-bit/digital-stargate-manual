'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const ROOT=path.dirname(__dirname);
const BASE=path.normalize('C:/ProgramData/DSG-DECam-V4');
const PYTHON='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const PYTHON_PIN='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const NODE='C:/Program Files/DSG-MARS-v12-Signer/node.exe';
const NODE_PIN='b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484';
const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const OPERATION='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const HOST='DSG-SHARED';
const ROLES={
    arb:['DSGDecamV4Arb','S-1-5-80-2107307969-1249070866-417315868-676651946-3192977956'],
    rq:['DSGDecamV4Rq','S-1-5-80-1943168923-1566456302-1074728005-3294900435-1105372377'],
    deployment:['DSGDecamV4Deployment','S-1-5-80-1971840987-1227746385-4222169090-3446975832-2680377561'],
    operator:['DSGDecamV4Operator','S-1-5-80-726993227-3746257700-2751424190-944329698-1838485362'],
};
const HASH=/^[a-f0-9]{64}$/;
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
function need(ok,label){if(!ok)throw Error(label);}
const bytes=row=>Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(row).sort(([a],[b])=>a<b?-1:a>b?1:0))));
function parse(raw){
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=65536,'DECAM_RECEIPT_KEY_SIZE');
    const row=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
    need(row&&typeof row==='object'&&!Array.isArray(row)&&bytes(row).equals(raw),'DECAM_RECEIPT_KEY_CANONICAL');
    return row;
}
function sameFields(row,fields){return Object.keys(row).length===fields.length&&fields.every(key=>Object.hasOwn(row,key));}
function base64(text){
    need(typeof text==='string'&&text.length<=65536,'DECAM_RECEIPT_KEY_FORMAT');
    const raw=Buffer.from(text,'base64');
    need(raw.length>0&&raw.toString('base64')===text,'DECAM_RECEIPT_KEY_FORMAT');
    return raw;
}

function bounded(file,cap=65536){
    const normalized=path.normalize(file),before=fs.lstatSync(normalized,{bigint:true});
    need(fs.realpathSync.native(normalized).toLowerCase()===normalized.toLowerCase()&&before.isFile()&&
        !before.isSymbolicLink()&&before.nlink===1n&&0n<before.size&&before.size<=BigInt(cap),
        'DECAM_RECEIPT_KEY_PATH');
    const fd=fs.openSync(normalized,'r');
    const same=other=>['dev','ino','birthtimeNs','size','mtimeNs'].every(key=>before[key]===other[key]);
    try{
        need(same(fs.fstatSync(fd,{bigint:true})),'DECAM_RECEIPT_KEY_CHANGED');
        const raw=Buffer.alloc(Number(before.size));
        if(fs.readSync(fd,raw,0,raw.length,0)!==raw.length||!same(fs.fstatSync(fd,{bigint:true}))||
            !same(fs.lstatSync(normalized,{bigint:true}))){
            raw.fill(0);
            throw Error('DECAM_RECEIPT_KEY_CHANGED');
        }
        return raw;
    }finally{fs.closeSync(fd);}
}

function assertBody(role,body,descriptor){
    const kind=descriptor.identifier;
    need(body.operation===OPERATION&&(body.host===HOST||kind==='operator-grant'||kind==='science-review'),
        'DECAM_RECEIPT_KEY_SCOPE');
    if(role==='arb'||role==='rq'){
        const track=kind.slice(0,-7);
        need(['science','composition','release'].includes(track)&&kind===track+'-review'&&
             body.schema===(track==='science'?'DECAM_ORION_REVIEW_V1':'BKL046_DECAM_SCM_COMPLETE_REVIEW_V1')&&
             body.role===role.toUpperCase()&&body.decision==='APPROVED'&&body.subjectSha256===descriptor.subjects[track]&&
             (role==='arb'?!Object.hasOwn(body,'arbSha256'):HASH.test(body.arbSha256)),
             'DECAM_RECEIPT_KEY_SCOPE');
        return;
    }
    const now=Date.now();
    need(Number.isSafeInteger(body.notBeforeMs)&&Number.isSafeInteger(body.expiresAtMs)&&
        body.notBeforeMs<=now&&now<body.expiresAtMs&&body.expiresAtMs-body.notBeforeMs<=86400000,
        'DECAM_RECEIPT_KEY_TIME');
    if(role==='operator'){
        need(kind==='operator-grant'&&body.schema==='DECAM_ORION_OPERATOR_GRANT_V1'&&body.maxStarts===1&&
            HASH.test(body.enrollmentSha256),'DECAM_RECEIPT_KEY_SCOPE');
    }else if(kind==='scientific-enrollment'){
        need(body.schema==='DECAM_ORION_NATIVE_ENROLLMENT_V2'&&body.subjectSha256===descriptor.subjects.science,
             'DECAM_RECEIPT_KEY_SCOPE');
    }else{
        const track=kind.slice(0,-11);
        need(['composition','release'].includes(track)&&kind===track+'-enrollment'&&
            body.schema==='BKL046_DECAM_SCM_COMPLETE_ENROLLMENT_V1'&&
            body.subjectSha256===descriptor.subjects[track]&&HASH.test(body.enrollmentSha256)&&
            HASH.test(body.operatorGrantSha256),'DECAM_RECEIPT_KEY_SCOPE');
    }
}

function bindVault({role,sid,python,key,verifyRole,authorizedAndConsumed,readPublic,readVault,bindKeyCustody}){
    need(Object.hasOwn(ROLES,role)&&key?.asymmetricKeyType==='ed25519'&&key.type==='public'&&
        [verifyRole,authorizedAndConsumed,readPublic,readVault,bindKeyCustody].every(fn=>typeof fn==='function'),
        'DECAM_RECEIPT_KEY_CONFIG');
    verifyRole();
    const der=key.export({format:'der',type:'spki'});
    const identity={schema:'BKL046_DECAM_V4_ROLE_IDENTITY_V1',operation:OPERATION,host:HOST,role,sid,
        spki:der.toString('base64'),spkiSha256:sha(der)};
    const {proof,commissionedAtUtc,...publicIdentity}=parse(readPublic());
    const signature=base64(proof);
    need(bytes(identity).equals(bytes(publicIdentity))&&Number.isFinite(Date.parse(commissionedAtUtc))&&
        signature.length===64&&crypto.verify(null,bytes({...identity,commissionedAtUtc}),key,signature),
        'DECAM_RECEIPT_KEY_PUBLIC_PROOF');
    const custody=bindKeyCustody({python,sid,publicKeySha256:identity.spkiSha256});
    const used=new Set();
    return function sign(raw,descriptor){
        const body=parse(raw);
        function guard(){
            verifyRole();
            need(descriptor?.role===role&&descriptor.bodySha256===sha(raw)&&
                descriptor.subjects&&['science','composition','release'].every(level=>HASH.test(descriptor.subjects[level])),
                'DECAM_RECEIPT_KEY_REQUEST');
            assertBody(role,body,descriptor);
            need(authorizedAndConsumed(descriptor,raw)===true,'DECAM_RECEIPT_KEY_AUTHORIZATION');
        }
        guard();
        need(!used.has(descriptor.bodySha256),'DECAM_RECEIPT_KEY_REPLAY');
        used.add(descriptor.bodySha256);
        const sealed=readVault();
        let blob;
        try{
            const row=parse(sealed),fields=Object.keys(identity);
            need(sameFields(row,[...fields,'blob','blobSha256'])&&fields.every(field=>row[field]===identity[field]),
                 'DECAM_RECEIPT_KEY_ROLE_DRIFT');
            blob=base64(row.blob);
            need(sha(blob)===row.blobSha256,'DECAM_RECEIPT_KEY_BLOB_PIN');
            const privateKey=custody.open(blob,row.blobSha256);
            guard();
            const answer=crypto.sign(null,raw,privateKey);
            need(crypto.verify(null,raw,key,answer),'DECAM_RECEIPT_KEY_SIGNATURE');
            return answer;
        }finally{
            blob?.fill(0);
            if(Buffer.isBuffer(sealed))sealed.fill(0);
        }
    };
}

function bindInstalled({role,servicePid,requestSha256,trustRaw,authorizedAndConsumed}){
    const python=path.normalize(PYTHON),node=path.normalize(NODE);
    const guard=path.join(__dirname,'ruolo.py');
    need(Object.hasOwn(ROLES,role)&&sha(trustRaw)===TRUST&&Number.isSafeInteger(servicePid)&&servicePid>0&&
        HASH.test(requestSha256)&&path.normalize(process.execPath).toLowerCase()===node.toLowerCase()&&
        sha(bounded(python,2*1024*1024))===PYTHON_PIN&&sha(bounded(node,256*1024*1024))===NODE_PIN&&
        sha(bounded(guard))==='71b6bfb72319005af08cca483ea574ad9d084be3a5de02adbcf7fde1af54589b',
        'DECAM_RECEIPT_KEY_CONTEXT');
    const [service,sid]=ROLES[role];
    const env=Object.fromEntries(Object.entries(process.env).filter(([name])=>!name.toUpperCase().startsWith('NODE_')));
    const verifyRole=()=>{
        const result=spawnSync(python,['-I','-S','-B',guard,role,String(servicePid),requestSha256],
            {encoding:'utf8',timeout:5000,maxBuffer:16384,windowsHide:true,env});
        need(result.status===0,'DECAM_RECEIPT_KEY_TOKEN');
        const row=JSON.parse(result.stdout);
        need(row.role===role&&row.service===service&&row.servicePid===servicePid&&row.callerPid===process.pid&&
            row.sid===sid&&row.session===0&&row.restricted===true&&row.requestSha256===requestSha256,
            'DECAM_RECEIPT_KEY_TOKEN');
    };
    verifyRole();
    const trust=JSON.parse(trustRaw);
    const key=crypto.createPublicKey({type:'spki',format:'der',key:base64(trust[role])});
    const source=path.join(BASE,'code','chiave.cjs');
    need(sha(bounded(source))==='04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5',
         'DECAM_RECEIPT_KEY_DPAPI_PIN');
    return bindVault({role,sid,python,key,verifyRole,authorizedAndConsumed,
        readPublic:()=>bounded(path.join(BASE,'public',role,'key.json')),
        readVault:()=>bounded(path.join(BASE,'vault',role,'key.dpapi.json')),
        bindKeyCustody:require(source).bindKeyCustody});
}

module.exports={bindVault,bindInstalled};
