"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");

const ROLES=["arb","rq","deployment","operator"];
const PIN=/^[a-f0-9]{64}$/;
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const samePath=(left,right)=>process.platform==="win32"?left.toLowerCase()===right.toLowerCase():left===right;
const identity=stat=>[stat.dev,stat.ino,stat.birthtimeNs].map(String).join(":");

function ordinary(file,kind){
    const stat=fs.lstatSync(file,{bigint:true});
    assert(kind==="directory"?stat.isDirectory():stat.isFile(),"ZTF_PUBLISH_OBJECT_TYPE");
    assert(samePath(fs.realpathSync.native(file),file),"ZTF_PUBLISH_REPARSE");
    return stat;
}

function readReceipt(file){
    const before=ordinary(file,"file");
    assert(before.size>0n&&before.size<=65536n,"ZTF_PUBLISH_RECEIPT_SIZE");
    const handle=fs.openSync(file,"r");
    try {
        const opened=fs.fstatSync(handle,{bigint:true});
        assert.equal(identity(opened),identity(before),"ZTF_PUBLISH_RECEIPT_SWAPPED");
        const raw=Buffer.alloc(Number(before.size));
        assert.equal(fs.readSync(handle,raw,0,raw.length,0),raw.length,"ZTF_PUBLISH_RECEIPT_SHORT");
        const after=fs.fstatSync(handle,{bigint:true});
        assert(after.size===opened.size&&after.mtimeNs===opened.mtimeNs,"ZTF_PUBLISH_RECEIPT_CHANGED");
        assert.equal(identity(ordinary(file,"file")),identity(opened),"ZTF_PUBLISH_RECEIPT_SWAPPED");
        return raw;
    } finally {
        fs.closeSync(handle);
    }
}

function publishReceipt({protectedDirectory,role,batchSha256,receipt}){
    assert(ROLES.includes(role)&&typeof batchSha256==="string"&&PIN.test(batchSha256),"ZTF_PUBLISH_SCOPE");
    assert(Buffer.isBuffer(receipt)&&receipt.length>0&&receipt.length<=65536,"ZTF_PUBLISH_RECEIPT_SIZE");
    const directory=path.resolve(protectedDirectory);
    assert.equal(path.basename(directory),role,"ZTF_PUBLISH_ROLE_DIRECTORY");
    const initial=identity(ordinary(directory,"directory"));
    const leaf=path.join(directory,batchSha256+".json");

    function verify(status){
        assert.equal(identity(ordinary(directory,"directory")),initial,"ZTF_PUBLISH_DIRECTORY_SWAPPED");
        const current=readReceipt(leaf);
        assert(current.equals(receipt),"ZTF_PUBLISH_RECEIPT_CONFLICT");
        return {status,receiptSha256:sha(current)};
    }
    try {
        return verify("EXISTING");
    } catch (error) {
        if(error.code!=="ENOENT") throw error;
    }

    const temp=path.join(directory,"."+crypto.randomUUID()+".partial");
    const handle=fs.openSync(temp,"wx");
    try {
        try {
            fs.writeFileSync(handle,receipt);
            fs.fsyncSync(handle);
        } finally {
            fs.closeSync(handle);
        }
        assert.equal(identity(ordinary(directory,"directory")),initial,"ZTF_PUBLISH_DIRECTORY_SWAPPED");
        let status="PUBLISHED";
        try {
            fs.linkSync(temp,leaf);
        } catch (error) {
            if(error.code!=="EEXIST") throw error;
            status="EXISTING";
        }
        return verify(status);
    } finally {
        if(identity(ordinary(directory,"directory"))===initial) fs.unlinkSync(temp);
    }
}

module.exports={publishReceipt,readReceipt,ordinary};

