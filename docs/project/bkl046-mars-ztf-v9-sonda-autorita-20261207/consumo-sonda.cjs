'use strict';

const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const pin=/^[a-f0-9]{64}$/;
const nonce=/^[a-f0-9]{32}$/;
const uuid4=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const operation='BKL046_MARS_ZTF_ORIENTATION_ONLY';

function directoryIdentity(directory) {
    const stat=fs.lstatSync(directory,{bigint:true});
    if(!stat.isDirectory()||stat.isSymbolicLink())throw Error('MARS_CLAIM_DIRECTORY_TYPE');
    return [stat.dev,stat.ino,stat.birthtimeNs].map(String).join(':');
}

function ancestors(directory) {
    const out=[];
    let current=directory;
    for(;;){
        out.push(current);
        const parent=path.dirname(current);
        if(parent===current)return out.reverse();
        current=parent;
    }
}

function sameFile(stat,other) {
    return ['dev','ino','birthtimeNs','size'].every(key=>stat[key]===other[key]);
}

function bindClaimStore(directory,expectedIdentity) {
    if(typeof directory!=='string'||!/^O:[\\/]/i.test(directory)||path.normalize(directory)!==directory||
       typeof expectedIdentity!=='string'||!/^\d+:\d+:\d+$/.test(expectedIdentity))
        throw Error('MARS_CLAIM_DIRECTORY_CONFIG');
    const chain=ancestors(directory).map(p=>[p,directoryIdentity(p)]);
    if(chain.at(-1)[1]!==expectedIdentity||new Set(chain.map(x=>x[1].split(':')[0])).size!==1)
        throw Error('MARS_CLAIM_DIRECTORY_PIN');
    function confirm(){
        if(chain.some(([p,id])=>directoryIdentity(p)!==id))throw Error('MARS_CLAIM_DIRECTORY_DRIFT');
    }
    function enrollmentRecord({sessionNonce,enrollmentSha256,operatorGrantSha256,subjectSha256,operation:requested}){
        if(typeof sessionNonce!=='string'||!nonce.test(sessionNonce)||
           ![enrollmentSha256,operatorGrantSha256,subjectSha256].every(x=>typeof x==='string'&&pin.test(x))||
           requested!==operation)
            throw Error('MARS_CLAIM_FIELDS');
        return Buffer.from(JSON.stringify({schema:'ZTF_ORIENTATION_ENROLLMENT_CONSUMED_V1',
            operation,sessionNonce,enrollmentSha256,operatorGrantSha256,subjectSha256})+'\n');
    }
    function bindingRecord(claim,live){
        if(!uuid4.test(live.reservation)||live.operation!==operation||
           !Number.isSafeInteger(live.session)||live.session<1||
           !Number.isSafeInteger(live.originalParentPid)||live.originalParentPid<1||
           ![live.activeSha256,live.originalSha256].every(x=>typeof x==='string'&&pin.test(x)))
            throw Error('MARS_CLAIM_BINDING_SCOPE');
        return Buffer.from(JSON.stringify({schema:'ZTF_ORIENTATION_CLAIM_RESERVATION_V1',
            operation,sessionNonce:claim.sessionNonce,claimSha256:claim.recordSha256,
            reservation:live.reservation,session:live.session,originalParentPid:live.originalParentPid,
            activeSha256:live.activeSha256,originalSha256:live.originalSha256})+'\n');
    }
    function readExact(file,expected){
        confirm();
        let fd;
        try{
            const before=fs.lstatSync(file,{bigint:true});
            if(!before.isFile()||before.nlink!==1n||before.size!==BigInt(expected.length))
                throw Error('MARS_CLAIM_READBACK');
            fd=fs.openSync(file,'r');
            const opened=fs.fstatSync(fd,{bigint:true});
            if(!sameFile(before,opened)||opened.nlink!==1n)throw Error('MARS_CLAIM_REPLACED');
            const read=Buffer.alloc(expected.length+1);
            const size=fs.readSync(fd,read,0,read.length,0);
            const after=fs.lstatSync(file,{bigint:true});
            if(size!==expected.length||!read.subarray(0,size).equals(expected)||!after.isFile()||
               after.nlink!==1n||!sameFile(before,after)||!sameFile(before,fs.fstatSync(fd,{bigint:true})))
                throw Error('MARS_CLAIM_READBACK');
        }catch(error){
            if(error.code==='ENOENT')throw Error('MARS_CLAIM_MISSING');
            throw error;
        }finally{if(fd!==undefined)fs.closeSync(fd);}
        confirm();
    }
    function writeExclusive(file,record){
        confirm();
        let fd;
        try{fd=fs.openSync(file,'wx');}
        catch(error){
            if(error.code==='EEXIST')throw Error('MARS_CLAIM_ALREADY_CONSUMED');
            throw error;
        }
        // A partial or empty file still consumes the nonce. No cleanup or retry.
        try{
            const opened=fs.fstatSync(fd,{bigint:true});
            if(!opened.isFile()||opened.nlink!==1n)throw Error('MARS_CLAIM_FILE_TYPE');
            fs.writeFileSync(fd,record);
            fs.fsyncSync(fd);
            const written=fs.fstatSync(fd,{bigint:true});
            if(written.size!==BigInt(record.length)||!sameFile(written,fs.lstatSync(file,{bigint:true})))
                throw Error('MARS_CLAIM_REPLACED');
        }finally{fs.closeSync(fd);}
        readExact(file,record);
    }
    function verifyClaim(details,claim){
        const record=enrollmentRecord(details);
        if(claim.sessionNonce!==details.sessionNonce || claim.recordSha256!==sha(record))
            throw Error('MARS_CLAIM_PROOF_SCOPE');
        readExact(path.join(directory,details.sessionNonce+'.json'),record);
    }
    return Object.freeze({
        claim(details){
            const record=enrollmentRecord(details);
            writeExclusive(path.join(directory,details.sessionNonce+'.json'),record);
            return Object.freeze({sessionNonce:details.sessionNonce,recordSha256:sha(record)});
        },
        bind(details,claim,live){
            verifyClaim(details,claim);
            writeExclusive(path.join(directory,details.sessionNonce+'-r4.json'),bindingRecord(claim,live));
            verifyClaim(details,claim);
        },
        join(details,claim,live){
            verifyClaim(details,claim);
            readExact(path.join(directory,details.sessionNonce+'-r4.json'),bindingRecord(claim,live));
            verifyClaim(details,claim);
        }
    });
}

module.exports={bindClaimStore,directoryIdentity};
