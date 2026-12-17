'use strict';

const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const pin=/^[a-f0-9]{64}$/;
const nonce=/^[a-f0-9]{32}$/;
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const operation='BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001';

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
    return Object.freeze({
        claim({sessionNonce,enrollmentSha256,operatorGrantSha256,subjectSha256,operation:requested}){
            if(typeof sessionNonce!=='string'||!nonce.test(sessionNonce)||
               ![enrollmentSha256,operatorGrantSha256,subjectSha256].every(x=>typeof x==='string'&&pin.test(x))||
               requested!==operation)
                throw Error('MARS_CLAIM_FIELDS');
            confirm();
            const file=path.join(directory,sessionNonce+'.json');
            const record=Buffer.from(JSON.stringify({schema:'MARS_PJSR_ENROLLMENT_CONSUMED_V1',
                operation,sessionNonce,enrollmentSha256,operatorGrantSha256,subjectSha256})+'\n');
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
            confirm();
            const before=fs.lstatSync(file,{bigint:true});
            const data=fs.readFileSync(file);
            const after=fs.lstatSync(file,{bigint:true});
            if(!before.isFile()||before.nlink!==1n||!sameFile(before,after)||!data.equals(record))
                throw Error('MARS_CLAIM_READBACK');
            confirm();
            return Object.freeze({sessionNonce,recordSha256:sha(record)});
        }
    });
}

module.exports={bindClaimStore,directoryIdentity};
