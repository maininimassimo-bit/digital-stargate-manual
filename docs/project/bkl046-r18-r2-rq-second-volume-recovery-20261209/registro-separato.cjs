'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');

const encode=value=>Buffer.from(JSON.stringify(value,Object.keys(value).sort()));
const marker='provision.json';
const record='before-sign.intent';

function identity(folder) {
    assert(path.isAbsolute(folder) && path.parse(folder).root.toUpperCase()==='C:\\'
        && path.basename(folder).startsWith('rq-anchor-'),'RQ_ANCHOR_PATH');
    const actual=fs.realpathSync.native(folder);
    const stat=fs.lstatSync(actual,{bigint:true});
    assert(actual===folder && stat.isDirectory() && !stat.isSymbolicLink() && stat.ino!==0n,'RQ_ANCHOR_OBJECT');
    return {path:actual,device:String(stat.dev),inode:String(stat.ino)};
}

function checkDirectory(expected) {
    assert(encode(identity(expected.path)).equals(encode(expected)),'RQ_ANCHOR_IDENTITY');
}

function provisionBytes(anchor,batch) {
    return encode({protocol:'DSG_R18_RQ_RECOVERY_ANCHOR_FIXTURE_V1',contextSha256:anchor,batch});
}

function provision(expected,anchor,batch,syncWrite) {
    checkDirectory(expected);
    syncWrite(path.join(expected.path,marker),provisionBytes(anchor,batch),'wx');
}

function observe(expected,anchor,batch) {
    checkDirectory(expected);
    assert(fs.readFileSync(path.join(expected.path,marker)).equals(provisionBytes(anchor,batch)),
        'RQ_ANCHOR_PROVISION');
    const leaf=path.join(expected.path,record);
    try {
        const attrs=fs.lstatSync(leaf,{bigint:true});
        assert(attrs.isFile() && !attrs.isSymbolicLink() && attrs.nlink===1n
            && attrs.size>0n && attrs.size<=8192n,'RQ_ANCHOR_FILE');
        const raw=fs.readFileSync(leaf);
        assert(BigInt(raw.length)===attrs.size,'RQ_ANCHOR_SIZE');
        return raw;
    } catch (error) {
        if (error.code==='ENOENT') return null;
        throw error;
    }
}

function commit(expected,anchor,batch,raw,syncWrite) {
    assert(observe(expected,anchor,batch)===null,'RQ_ANCHOR_ALREADY_COMMITTED');
    syncWrite(path.join(expected.path,record),raw,'wx');
    const actual=observe(expected,anchor,batch);
    assert(actual!==null && actual.equals(raw),'RQ_ANCHOR_READBACK');
}

module.exports={identity,provision,observe,commit};
