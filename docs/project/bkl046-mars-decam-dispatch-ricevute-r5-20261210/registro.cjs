'use strict';
const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const HASH=/^[a-f0-9]{64}$/;
const OPERATIONS={arb:['review'],rq:['review'],deployment:['enrollment','bindings'],operator:['grant']};
const IDENTIFIERS={
    review:['science-review','composition-review','release-review'],
    enrollment:['scientific-enrollment'],
    grant:['operator-grant'],
    bindings:['composition-enrollment','release-enrollment'],
};
const SUBJECTS=['science','composition','release'];
const hash=raw=>createHash('sha256').update(raw).digest('hex');
function need(ok,label){if(!ok)throw Error(label);}
function exact(value,fields){
    return value&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).length===fields.length&&
        fields.every(key=>Object.hasOwn(value,key));
}
function same(left,right,fields){return fields.every(key=>left[key]===right[key]);}
function fileFacts(file){
    const stat=fs.lstatSync(file,{bigint:true});
    need(stat.isFile()&&!stat.isSymbolicLink()&&stat.nlink===1n&&0n<stat.size&&stat.size<=8192n&&
        fs.realpathSync.native(file).toLowerCase()===file.toLowerCase(),'DECAM_RECEIPT_REGISTER_RECORD');
    return stat;
}
function stable(file){
    const fields=['dev','ino','birthtimeNs','size','mtimeNs'];
    const before=fileFacts(file);
    const fd=fs.openSync(file,'r');
    try{
        const raw=fs.readFileSync(fd);
        need(BigInt(raw.length)===before.size&&same(before,fs.fstatSync(fd,{bigint:true}),fields)&&
            same(before,fileFacts(file),fields),'DECAM_RECEIPT_REGISTER_RECORD_DRIFT');
        return raw;
    }finally{fs.closeSync(fd);}
}

function bindRegister({root,role,operation,requestSha256,review,readReview,clock=Date.now}){
    need(Object.hasOwn(OPERATIONS,role)&&OPERATIONS[role].includes(operation)&&HASH.test(requestSha256)&&
        typeof readReview==='function'&&path.isAbsolute(root),'DECAM_RECEIPT_REGISTER_SCOPE');
    const real=fs.realpathSync.native(root);
    const identity=fs.lstatSync(root,{bigint:true});
    need(real.toLowerCase()===root.toLowerCase()&&identity.isDirectory()&&!identity.isSymbolicLink(),
        'DECAM_RECEIPT_REGISTER_ROOT');
    need(Buffer.isBuffer(review)&&review.length>0&&review.length<=8192,'DECAM_RECEIPT_REGISTER_AUTHORITY');
    const record=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(review));
    need(exact(record,['schema','role','operation','requestSha256','subjects','evidenceSha256','notBeforeMs','expiresAtMs'])&&
        record.schema==='BKL046_DECAM_RECEIPT_AUTHORIZATION_R5_V1'&&record.role===role&&record.operation===operation&&
        record.requestSha256===requestSha256&&exact(record.subjects,SUBJECTS)&&
        [...Object.values(record.subjects),record.evidenceSha256].every(pin=>typeof pin==='string'&&HASH.test(pin))&&
        [record.notBeforeMs,record.expiresAtMs].every(Number.isSafeInteger)&&
        record.expiresAtMs-record.notBeforeMs<=86400000,'DECAM_RECEIPT_REGISTER_AUTHORITY');
    const approvalPin=hash(review),claimed=new Map();
    function current(){
        const time=clock();
        need(Number.isSafeInteger(time)&&record.notBeforeMs<=time&&time<record.expiresAtMs&&
            hash(readReview())===approvalPin&&
            same(identity,fs.lstatSync(root,{bigint:true}),['dev','ino','birthtimeNs'])&&
            fs.realpathSync.native(root).toLowerCase()===real.toLowerCase(),'DECAM_RECEIPT_REGISTER_DRIFT');
    }
    function guard(envelope){
        current();
        return envelope.role===role&&IDENTIFIERS[operation].includes(envelope.identifier)&&
            typeof envelope.bodySha256==='string'&&HASH.test(envelope.bodySha256)&&
            exact(envelope.subjects,SUBJECTS)&&same(envelope.subjects,record.subjects,SUBJECTS);
    }
    function consume(envelope){
        need(guard(envelope),'DECAM_RECEIPT_REGISTER_UNAUTHORIZED');
        const key=hash(Buffer.from(JSON.stringify([role,envelope.identifier,envelope.bodySha256])));
        const file=path.join(root,key+'.json');
        const raw=Buffer.from(JSON.stringify({schema:'BKL046_DECAM_RECEIPT_CONSUMED_R5_V1',
            role,operation,requestSha256,approvalPin,identifier:envelope.identifier,bodySha256:envelope.bodySha256}));
        let fd;
        try{fd=fs.openSync(file,'wx');}
        catch(error){if(error.code==='EEXIST')return false;throw error;}
        try{
            fs.writeFileSync(fd,raw);
            fs.fsyncSync(fd);
        }finally{fs.closeSync(fd);}
        need(stable(file).equals(raw),'DECAM_RECEIPT_REGISTER_READBACK');
        current();
        claimed.set(key,{file,raw});
        return true;
    }
    function authorizedAndConsumed(envelope,body){
        if(!guard(envelope)||hash(body)!==envelope.bodySha256)return false;
        const key=hash(Buffer.from(JSON.stringify([role,envelope.identifier,envelope.bodySha256])));
        const entry=claimed.get(key);
        return Boolean(entry&&stable(entry.file).equals(entry.raw));
    }
    current();
    return Object.freeze({guard,consume,authorizedAndConsumed,authorizationSha256:approvalPin});
}
module.exports={bindRegister,stable};
