'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');

const encode=value=>Buffer.from(JSON.stringify(value,Object.keys(value).sort()));
const marker='provision.json';
const record='before-sign.intent';
const available='permit-ready.json';
const consumed='permit-spent.json';

function identity(folder) {
    assert(path.isAbsolute(folder) && path.parse(folder).root.toUpperCase()==='C:\\'
        && path.basename(folder).startsWith('rq-anchor-'),'RQ_ANCHOR_PATH');
    const actual=fs.realpathSync.native(folder);
    const stat=fs.lstatSync(actual,{bigint:true});
    assert(actual===folder && stat.isDirectory() && !stat.isSymbolicLink() && stat.ino!==0n,'RQ_ANCHOR_OBJECT');
    return {path:actual,device:String(stat.dev),inode:String(stat.ino)};
}

function checkDirectory(expected) {
    const {path:folder,device,inode}=expected;
    assert(encode(identity(folder)).equals(encode({path:folder,device,inode})),'RQ_ANCHOR_IDENTITY');
}

function permitBytes(batch) {
    return encode({protocol:'DSG_R18_RQ_ONE_SHOT_PERMIT_FIXTURE_V1',batch});
}

function permitIdentity(file,batch) {
    try {
        const attrs=fs.lstatSync(file,{bigint:true});
        assert(attrs.isFile() && !attrs.isSymbolicLink() && attrs.nlink===1n
            && attrs.ino!==0n,'RQ_PERMIT_OBJECT');
        assert(fs.readFileSync(file).equals(permitBytes(batch)),'RQ_PERMIT_BYTES');
        return {device:String(attrs.dev),inode:String(attrs.ino)};
    } catch (error) {
        if (error.code==='ENOENT') return null;
        throw error;
    }
}

function enroll(folder,batch,syncWrite) {
    const root=identity(folder);
    const leaf=path.join(root.path,available);
    syncWrite(leaf,permitBytes(batch),'wx');
    const permit=permitIdentity(leaf,batch);
    assert(permit!==null && permit.device===root.device,'RQ_PERMIT_VOLUME');
    return {...root,permit};
}

function permitState(expected,batch) {
    const ready=permitIdentity(path.join(expected.path,available),batch);
    const spent=permitIdentity(path.join(expected.path,consumed),batch);
    assert((ready===null)!==(spent===null),'RQ_PERMIT_PRESENCE');
    assert(encode(ready||spent).equals(encode(expected.permit)),'RQ_PERMIT_IDENTITY');
    return ready===null?'spent':'ready';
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
    const permit=permitState(expected,batch);
    const leaf=path.join(expected.path,record);
    try {
        const attrs=fs.lstatSync(leaf,{bigint:true});
        assert(attrs.isFile() && !attrs.isSymbolicLink() && attrs.nlink===1n
            && attrs.size>0n && attrs.size<=8192n,'RQ_ANCHOR_FILE');
        const raw=fs.readFileSync(leaf);
        assert(BigInt(raw.length)===attrs.size,'RQ_ANCHOR_SIZE');
        return {permit,mirror:raw};
    } catch (error) {
        if (error.code==='ENOENT') return {permit,mirror:null};
        throw error;
    }
}

function spend(expected,anchor,batch,move) {
    const before=observe(expected,anchor,batch);
    assert(before.permit==='ready' && before.mirror===null,'RQ_PERMIT_SPENT');
    move(expected.path);
    const after=observe(expected,anchor,batch);
    assert(after.permit==='spent' && after.mirror===null,'RQ_PERMIT_CONSUMPTION');
}

function commit(expected,anchor,batch,raw,syncWrite) {
    const before=observe(expected,anchor,batch);
    assert(before.permit==='spent' && before.mirror===null,'RQ_ANCHOR_ORDER');
    syncWrite(path.join(expected.path,record),raw,'wx');
    const after=observe(expected,anchor,batch);
    assert(after.permit==='spent' && after.mirror!==null && after.mirror.equals(raw),'RQ_ANCHOR_READBACK');
}

module.exports={enroll,provision,observe,spend,commit};
