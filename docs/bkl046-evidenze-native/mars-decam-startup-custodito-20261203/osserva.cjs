'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const OP='BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001';
const LIBRARY='79e2c74eda7dd1aad5b1ed799eae7c6e0d4b7b624f52eddd5eff773bb4b2a38b';
const FRAGMENT='82b7946636ba3be29ae988c9a6af231d88de3f4bb9e0b997ac6fb10e1b34f499';
const SHA=/^[a-f0-9]{64}$/;
const UUID=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const digest=value=>crypto.createHash('sha256').update(value).digest('hex');
const canonical=row=>Buffer.from(JSON.stringify(Object.fromEntries(Object.keys(row).sort().map(key=>[key,row[key]]))));

function need(condition,error){
    if(!condition) throw Error(error);
}

function comparable(value){return path.normalize(value).toLowerCase();}
function identity(stats){return [stats.dev,stats.ino,stats.birthtimeNs,stats.size,stats.mtimeNs].map(String).join(':');}

function observePrepared({root,scope,expectedBindingSha256,leaseStillLive}){
    need(/^O:[\\/]/i.test(root)&&UUID.test(scope.reservation)&&scope.operation===OP&&
         Number.isSafeInteger(scope.originalParentPid)&&scope.originalParentPid>0&&
         Number.isSafeInteger(scope.session)&&scope.session>0&&SHA.test(expectedBindingSha256),
         'DECAM_PREPARED_SCOPE');
    const directory=path.join(root,scope.reservation);
    function snapshotDir(){
        const info=fs.lstatSync(directory,{bigint:true});
        need(info.isDirectory()&&!info.isSymbolicLink()&&
             comparable(fs.realpathSync.native(directory))===comparable(directory),'DECAM_PREPARED_DIRECTORY');
        return identity(info);
    }
    const before=snapshotDir();
    function read(name,max){
        const full=path.join(directory,name);
        const info=fs.lstatSync(full,{bigint:true});
        need(info.isFile()&&!info.isSymbolicLink()&&info.nlink===1n&&0n<info.size&&info.size<=BigInt(max),
             'DECAM_PREPARED_FILE');
        const fd=fs.openSync(full,'r');
        try{
            const opened=fs.fstatSync(fd,{bigint:true});
            need(identity(info)===identity(opened),'DECAM_PREPARED_FILE_REPLACED');
            const value=fs.readFileSync(fd);
            need(BigInt(value.length)===info.size&&identity(info)===identity(fs.fstatSync(fd,{bigint:true}))&&
                 identity(info)===identity(fs.lstatSync(full,{bigint:true})),'DECAM_PREPARED_FILE_DRIFT');
            return value;
        }finally{fs.closeSync(fd);}
    }
    need(leaseStillLive(scope)===true,'DECAM_PREPARED_LEASE');
    const raw=read('decam-start-prepared.json',4096);
    const entry=read('decam-startup.js',2*1024*1024);
    const fragment=read('decam-fragment.xspd',2*1024*1024);
    need(entry.subarray(0,11).equals(Buffer.from('#engine v8\n'))&&digest(fragment)===FRAGMENT,
         'DECAM_PREPARED_SOURCE');
    const call=Buffer.from('\nrunDecamPjsrEntry(');
    const end=Buffer.from(');\n');
    const index=entry.lastIndexOf(call);
    need(index>0&&entry.subarray(-end.length).equals(end)&&digest(entry.subarray(0,index))===LIBRARY&&
         digest(entry.subarray(index+call.length,-end.length))===expectedBindingSha256,
         'DECAM_PREPARED_ENTRY_BINDING');
    const expected={schema:'BKL046_DECAM_START_PREPARED_V1',reservation:scope.reservation,operation:OP,
        originalParentPid:scope.originalParentPid,session:scope.session,slot:221,
        bindingSha256:expectedBindingSha256,entrySha256:digest(entry),entryBytes:entry.length,
        fragmentSha256:FRAGMENT,fragmentBytes:fragment.length};
    need(raw.equals(canonical(expected))&&raw.equals(read('decam-start-prepared.json',4096))&&
         before===snapshotDir()&&leaseStillLive(scope)===true,'DECAM_PREPARED_BINDING');
    return Object.freeze(expected);
}

module.exports={observePrepared};
