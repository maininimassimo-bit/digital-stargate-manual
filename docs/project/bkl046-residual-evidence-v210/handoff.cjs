"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {createHash}=require("node:crypto");
const sha=raw=>createHash("sha256").update(raw).digest("hex");
const hex=/^[0-9a-f]{64}$/;
const keys=(value,names)=>value&&typeof value==="object"&&!Array.isArray(value)&&
    Object.keys(value).length===names.length&&names.every(key=>Object.hasOwn(value,key));

function identity(stat){
    return ["dev","ino","size","nlink","mtimeNs","ctimeNs"].map(key=>stat[key]);
}
function regular(file){
    const before=fs.lstatSync(file,{bigint:true});
    assert(before.isFile()&&!before.isSymbolicLink()&&before.nlink===1n&&
        before.size>0n&&before.size<=8192n,"handoff stable file");
    const fd=fs.openSync(file,"r");
    try {
        const old=identity(before);
        assert.deepEqual(identity(fs.fstatSync(fd,{bigint:true})),old,"handoff at open");
        const bytes=fs.readFileSync(fd);
        assert.equal(BigInt(bytes.length),before.size,"handoff extent");
        assert.deepEqual(identity(fs.fstatSync(fd,{bigint:true})),old,"handoff changed in read");
        assert.deepEqual(identity(fs.lstatSync(file,{bigint:true})),old,"handoff path changed");
        return bytes;
    } finally {fs.closeSync(fd);}
}
function loadHandoff(expected, directory, processIdentity, now=Date.now()) {
    assert(keys(expected,["file","sha256"])&&hex.test(expected.sha256)&&path.isAbsolute(directory),
        "authenticated handoff pin required");
    assert.equal(path.normalize(expected.file),path.join(directory,"handoff.json"),"handoff fixed leaf");
    assert.equal(fs.realpathSync.native(directory),path.normalize(directory),"handoff fixed directory");
    const raw=regular(expected.file);
    assert.equal(sha(raw),expected.sha256,"handoff hash");
    const body=JSON.parse(raw);
    assert(keys(body,["schema","scope","context","binding","output","notBeforeMs","expiresMs"]) &&
        body.schema==="BKL046_DRIZZLE_LAYOUT_HELPER_HANDOFF_V1" &&
        body.scope==="CANONICAL_LAYOUT_ONLY","handoff limited scope");
    assert(Number.isSafeInteger(body.notBeforeMs)&&Number.isSafeInteger(body.expiresMs)&&
        body.expiresMs-body.notBeforeMs>0&&body.expiresMs-body.notBeforeMs<=30000&&
        now>=body.notBeforeMs&&now<body.expiresMs,"handoff time window");
    assert.equal(body.context.binding.peerPid,processIdentity.ppid,"handoff parent");
    assert.equal(body.context.binding.helperPid,processIdentity.pid,"handoff own helper");
    assert.equal(path.normalize(body.output),path.join(directory,"output"),"handoff output root");
    for(const field of ["reservation","pid","creationFiletime","bindingSha256","descriptorSha256"])
        assert.equal(body.binding[field],body.context.binding[field],"handoff identity field "+field);
    return body;
}
function claimHandoff(directory,expected,body,authority,expectedGeneration) {
    assert(hex.test(expectedGeneration)&&authority()===expectedGeneration,"live handoff generation");
    const data=Buffer.from(JSON.stringify({schema:"BKL046_HANDOFF_CONSUMED_V1",
        handoffSha256:expected.sha256,reservation:body.binding.reservation,
        helperPid:body.context.binding.helperPid,generation:expectedGeneration})+"\n");
    const leaf=path.join(directory,"handoff.claim.json");
    const fd=fs.openSync(leaf,"wx");
    try {
        fs.writeFileSync(fd,data);
        fs.fsyncSync(fd);
    } finally {fs.closeSync(fd);}
    assert(regular(leaf).equals(data)&&authority()===expectedGeneration,"claim readback/current generation");
}
module.exports={loadHandoff,claimHandoff};
