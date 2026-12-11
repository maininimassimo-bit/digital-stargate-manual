"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {once}=require("node:events");
const {compileFunction}=require("node:vm");
const {createHash}=require("node:crypto");
const {spawn}=require("node:child_process");

const OPERATION="BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001";
const PIN="2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2";
const R4="K:/DigitalStarGate/pixinsight-coordination-20261114-r1";
const sha=raw=>createHash("sha256").update(raw).digest("hex");

function installedAdapter(createGuardian) {
    const filename=path.join(R4,"original-parent-adapter.cjs");
    const code=fs.readFileSync(filename);
    assert.equal(sha(code),PIN,"installed R4 adapter differs");
    const module={exports:{}};
    compileFunction(code.toString("utf8"),["require","module"],{filename})(name=>{
        if(name==="node:child_process") return {spawn:createGuardian};
        assert.equal(name,"node:path");
        return path;
    },module);
    return module.exports;
}

async function enter({python,checkAuthority,startParent,collectBinding,checkExitEvidence,
                      guardianFactory=spawn}) {
    assert(path.isAbsolute(python));
    const approved=await checkAuthority();
    assert(approved.operation===OPERATION&&approved.arbApproved===true&&
        approved.rqApproved===true&&approved.deploymentAuthenticated===true,"review and deployment required");
    let guardian, original, exit;
    const adapter=installedAdapter((...args)=>{
        assert(!guardian,"R4 guardian already consumed");
        guardian=guardianFactory(...args);
        return guardian;
    });
    try {
        const owner=await adapter.startOriginal({identityProtocol:"DSG_PARENT_IDENTITY_FD3_V2",
            python,milestone:"BKL-046",operation:OPERATION,start(){
                original=startParent();
                exit=once(original,"close");
                exit.catch(()=>{});
                return original;
            }});
        assert.equal(owner.child,original);
        const envelope=await collectBinding(owner.identity,guardian);
        assert(envelope.operation===OPERATION&&envelope.parentPid===owner.identity.pid&&
            envelope.parentCreationFiletime===owner.identity.creationFiletime&&envelope.guardianPid===guardian.pid&&
            envelope.operatorPid===process.pid&&/^[0-9a-f-]{36}$/.test(envelope.reservation),
            "admitted original binding differs");
        assert.deepEqual(await checkAuthority(),approved,"authority changed before parent dispatch");
        original.stdin.end(JSON.stringify(envelope)+"\n");
        const [code,signal]=await exit;
        assert(code===0&&signal===null,"original parent failed or received signal");
        assert.equal(await checkExitEvidence(envelope),true,"owned normal exit evidence required");
        assert.deepEqual(await checkAuthority(),approved,"authority changed before R4 release");
        const result=await owner.release();
        assert.equal(result.status,"LEASE_RELEASED");
        return {reservation:envelope.reservation,released:true};
    } finally {
        if(original && !original.stdin.destroyed && !original.stdin.writableEnded) original.stdin.end();
        if(guardian && !guardian.stdin.destroyed && !guardian.stdin.writableEnded) guardian.stdin.end();
    }
}

module.exports={enter,OPERATION};
