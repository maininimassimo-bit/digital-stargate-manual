'use strict';
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const {makeAuthorityVerifier,makeGuardianReleaseVerifier}=require('./authority.cjs');
const hex=/^[a-f0-9]{64}$/;
const uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const operationFormat=/^[a-f0-9]{32}$/;
const hash=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const normalize=p=>path.win32.normalize(p).toLowerCase();
const same=(a,b)=>['dev','ino','birthtimeNs','size','mtimeNs'].every(k=>a[k]===b[k]);
const identity=s=>[s.dev,s.ino,s.birthtimeNs].map(String).join(':');
const stringify=v=>Array.isArray(v)?'['+v.map(stringify).join(',')+']':
    v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+stringify(v[k])).join(',')+'}':
    JSON.stringify(v);

function exact(row,keys) {
    if(!row||Array.isArray(row)||Object.keys(row).sort().join()!==[...keys].sort().join())
        throw Error('R4_INSTALLED_POLICY_FIELDS');
}

function local(p) {
    return typeof p==='string'&&/^[A-Za-z]:[\\/]/.test(p)&&path.isAbsolute(p)&&
        !p.slice(2).includes(':')&&!p.split(/[\\/]/).some(part=>part==='.'||part==='..');
}

function attestPath(p) {
    if(!local(p)||normalize(fs.realpathSync.native(p))!==normalize(p))
        throw Error('R4_INSTALLED_POLICY_ALIAS');
    let current=p;
    for(;;){
        if(fs.lstatSync(current).isSymbolicLink())throw Error('R4_INSTALLED_POLICY_ALIAS');
        const parent=path.dirname(current);
        if(parent===current)break;
        current=parent;
    }
}

function readBound(p,max,expected){
    attestPath(p);
    const first=fs.lstatSync(p,{bigint:true});
    if(!first.isFile()||first.nlink!==1n||first.size<=0n||first.size>BigInt(max))
        throw Error('R4_INSTALLED_POLICY_FILE');
    const fd=fs.openSync(p,'r');
    try{
        if(!same(first,fs.fstatSync(fd,{bigint:true})))throw Error('R4_INSTALLED_POLICY_CHANGED');
        const raw=Buffer.alloc(Number(first.size));
        for(let offset=0;offset<raw.length;){
            const size=fs.readSync(fd,raw,offset,raw.length-offset,null);
            if(!size)throw Error('R4_INSTALLED_POLICY_CHANGED');
            offset+=size;
        }
        if(!same(first,fs.fstatSync(fd,{bigint:true}))||!same(first,fs.lstatSync(p,{bigint:true}))||
           (expected!==undefined&&hash(raw)!==expected))
            throw Error('R4_INSTALLED_POLICY_CHANGED');
        return raw;
    }finally{fs.closeSync(fd);}
}

function loadRef(ref,max){
    exact(ref,['path','sha256']);
    if(typeof ref.sha256!=='string'||!hex.test(ref.sha256))
        throw Error('R4_INSTALLED_POLICY_PIN');
    return readBound(ref.path,max,ref.sha256);
}

function decode(raw){
    const text=new TextDecoder('utf-8',{fatal:true}).decode(raw);
    const row=JSON.parse(text);
    if(stringify(row)!==text)throw Error('R4_INSTALLED_POLICY_CANONICAL');
    return row;
}

function directory(ref){
    exact(ref,['path','identity']);
    attestPath(ref.path);
    const info=fs.lstatSync(ref.path,{bigint:true});
    if(!info.isDirectory()||identity(info)!==ref.identity)throw Error('R4_INSTALLED_POLICY_DIRECTORY');
}

function makeInstalledReleasePolicy({descriptor,trustedTrustSha256,readGuardianBinding}) {
    if(typeof trustedTrustSha256!=='string'||!hex.test(trustedTrustSha256)||
       typeof readGuardianBinding!=='function')throw Error('R4_INSTALLED_POLICY_AUTHORITY');
    const policy=decode(loadRef(descriptor,65536));
    exact(policy,['protocol','operation','subjectSha256','plan','approval','execution','ledger','trust','arb','rq','owner']);
    if(policy.protocol!=='DSG_BKL051_R4_RELEASE_INSTALLATION_V1'||!operationFormat.test(policy.operation)||
       !hex.test(policy.subjectSha256)||policy.trust?.sha256!==trustedTrustSha256)
        throw Error('R4_INSTALLED_POLICY_SCOPE');
    const [trustRaw,arbRaw,rqRaw,ownerRaw]=['trust','arb','rq','owner'].map(role=>loadRef(policy[role],65536));
    loadRef(policy.plan,1_048_576);
    loadRef(policy.approval,1_048_576);
    directory(policy.execution);
    directory(policy.ledger);
    const grant=hash(ownerRaw);
    const consumedPath=path.join(policy.ledger.path,grant+'-r4.json');

    function enrollmentCurrent() {
        directory(policy.ledger);
        const raw=readBound(path.join(policy.ledger.path,grant+'.json'),4096);
        const expected=Buffer.from(JSON.stringify({grant,operation:policy.operation,subjectSha256:policy.subjectSha256}));
        if(!raw.equals(expected))
            throw Error('R4_INSTALLED_POLICY_START_GRANT');
    }

    const authority={
        trustRaw,arbRaw,rqRaw,ownerRaw,trustSha256:trustedTrustSha256,
        subjectSha256:policy.subjectSha256,operation:policy.operation,
        planSha256:policy.plan.sha256,approvalSha256:policy.approval.sha256,
    };
    const verify=makeGuardianReleaseVerifier({
        ...authority,readGuardianBinding,
        readConsumedGrant(){
            enrollmentCurrent();
            directory(policy.execution);
            return decode(readBound(consumedPath,4096));
        },
    });
    function preflight() {
        enrollmentCurrent();
        directory(policy.execution);
        try {
            fs.lstatSync(consumedPath);
            throw Error('R4_INSTALLED_POLICY_ALREADY_BOUND');
        } catch(error) {
            if(error.code!=='ENOENT')throw error;
        }
        const check=makeAuthorityVerifier({...authority,readLiveReservation:()=>null});
        return check({action:'ACQUIRE',operation:policy.operation,reservation:null,
            planSha256:policy.plan.sha256,approvalSha256:policy.approval.sha256}).expiresAtMs;
    }
    function bind() {
        enrollmentCurrent();
        directory(policy.execution);
        const live=readGuardianBinding();
        exact(live,['operation','reservation','original','coordinatorPid']);
        if(live.operation!==policy.operation||!uuid.test(live.reservation))
            throw Error('R4_INSTALLED_POLICY_START_BINDING');
        fs.writeFileSync(consumedPath,stringify({...live,grant,subjectSha256:policy.subjectSha256}),
            {flag:'wx',flush:true});
        directory(policy.ledger);
    }
    return Object.freeze({execution:policy.execution.path,operation:policy.operation,preflight,bind,verify});
}

module.exports={makeInstalledReleasePolicy};
