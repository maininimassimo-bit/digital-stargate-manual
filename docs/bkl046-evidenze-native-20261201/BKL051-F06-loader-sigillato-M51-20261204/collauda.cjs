"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const cp=require("node:child_process");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const {EventEmitter}=require("node:events");
const [before,after,bootstrapEntry,output]=process.argv.slice(2);
const digest=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const latest="3a8e3c275a9f63f0fbcda3f1952e90a6b3ccdd52ff916818edb814b871970fd3";
const historical="a37d298581f9b01742dbcd97e047b44cda43371f1f42ad5af86cd4ab966bf899";
const operation="05664aa9514d4debb235d72284e00693";

function configure(root,expected,error){
    const sealed=path.join(root,"launcher");
    const {verifyPackage}=require(path.join(sealed,"pinned-loader.cjs"));
    const raw=fs.readFileSync(path.join(root,"review-subject.json"));
    assert.equal(digest(raw),expected);
    const {bootstrapBinding:binding}=JSON.parse(raw);
    const verified=verifyPackage({directory:sealed,
        manifestSha256:digest(fs.readFileSync(path.join(sealed,"launcher-manifest.json"))),
        bootstrapBinding:binding,expectedSubjectSha256:expected});
    assert.equal(verified.moduleCount,24);
    const loader=fs.readFileSync(bootstrapEntry,"ascii");
    assert.equal(digest(loader),binding.bootstrapEntrySha256);
    const dormant=path.join(path.dirname(output),"no-preflight-writes");
    const trust=fs.readFileSync(path.join(root,"review-only.invalid.json"));
    const authorityBytes={trust,arb:Buffer.from("{}"),rq:Buffer.from("{}"),owner:Buffer.from("{}"),
        verifier:fs.readFileSync(path.join(sealed,"authority.cjs"))};
    assert.throws(()=>verified.configure({deployment:{
        subjectSha256:expected,python:binding.pythonExecutable,pythonSha256:binding.pythonExecutableSha256,
        bootstrapSha256:binding.bootstrapSourceSha256,manifestSha256:binding.bootstrapManifestSha256,
        bootstrapEntrySha256:binding.bootstrapEntrySha256,loaderSha256:binding.loaderSha256,
        loader,prepare:{command:"PREPARE",budgetSeconds:3600,planSha256:"a".repeat(64),approvalSha256:"b".repeat(64)},
        execution:dormant,grantLedger:dormant,nativeDiagnostic:path.join(dormant,"diagnostic.json"),
        trustSha256:digest(trust),window:{session:2}
    },authorityBytes}),error);
    assert.equal(fs.existsSync(dormant),false);
}

function fixture(){
    let now=0n,callback,timer;
    const source=fs.readFileSync(path.join(after,"launcher","handoff.cjs"),"utf8");
    const module={exports:{}};
    vm.compileFunction(source,["module","process","setTimeout","clearTimeout"])(module,
        {pid:process.pid,hrtime:{bigint:()=>now}},fn=>{timer=fn;return fn;},
        fn=>{if(timer===fn)timer=null;});
    const pipe=new EventEmitter();
    pipe.writable=true;
    let sends=0,destroyed=0;
    pipe.end=(bytes,fn)=>{sends++;assert.ok(bytes.endsWith("\n"));callback=fn;};
    pipe.destroy=()=>{destroyed++;};
    const child=new EventEmitter();
    Object.assign(child,{pid:6612,stdio:[{}, {}, {}, {}, pipe],exitCode:null,signalCode:null,kill:()=>assert.fail("process signalled")});
    const identity={pid:child.pid,status:"ORIGINAL_BOUND",callerPid:process.pid};
    const grant={operation,reservation:"02d8f81d-fe28-430b-a80f-a73fe7bd6149",guardianPid:2222,
        activeSha256:"a".repeat(64),originalSha256:"b".repeat(64)};
    const payload=Object.fromEntries(["trust","arb","rq","owner","verifier"].map(k=>[k,Buffer.alloc(50000)]));
    return {start:()=>module.exports.sendAuthorityToOriginal({child,identity},grant,payload),
        child,pipe,current:()=>({sends,destroyed,timerPending:!!timer}),
        expire(){timer();},complete:err=>callback(err),setTime(value){now=value;}};
}

async function main(){
    let spawnCalls=0;
    const nativeSpawn=cp.spawn;
    cp.spawn=()=>{spawnCalls++;throw Error("unexpected process spawn");};
    try {
        configure(before,historical,/F06_PACKAGE_IMPORT:node:util/);
        configure(after,latest,/F06_AUTHORITY_FIELDS|F06_AUTHORITY_TRUST_ROLES/);
    } finally {cp.spawn=nativeSpawn;}
    assert.equal(spawnCalls,0);

    const passed=[];
    for(const mode of ["success","stalledWrite","lateCallback","closedPipe","exitedParent","writeCallbackError"]){
        const f=fixture();
        const task=f.start();
        const expected={stalledWrite:/TIMEOUT/,lateCallback:/TIMEOUT/,closedPipe:/PIPE_CLOSED/,
                        exitedParent:/PARENT_EXITED/,writeCallbackError:/TEST_WRITE_ERROR/}[mode];
        const checking=expected?assert.rejects(task,expected):task;
        if(mode==="success")f.complete();
        if(mode==="stalledWrite")f.expire();
        if(mode==="lateCallback"){f.setTime(15_000_000_000n);f.complete();}
        if(mode==="closedPipe")f.pipe.emit("close");
        if(mode==="exitedParent"){f.child.exitCode=1;f.child.emit("exit",1,null);}
        if(mode==="writeCallbackError")f.complete(Error("TEST_WRITE_ERROR"));
        await checking;
        if(mode!=="success")f.complete();
        assert.throws(f.start,/F06_HANDOFF_NOT_ORIGINAL/);
        assert.deepEqual(f.current(),{sends:1,destroyed:mode==="success"?0:1,timerPending:false});
        passed.push(mode);
    }
    fs.writeFileSync(output,JSON.stringify({schema:"BKL051_F06_SEALED_ENTRY_AND_FD4_FIXTURE_V1",
        oldSubjectSha256:historical,subjectSha256:latest,oldClosedAtBuiltinImport:true,
        correctedReachedInvalidAuthorityCheck:true,spawnCalls,checkedHandoffCases:passed,
        canonicalAdmission:false,nativeExecutions:0},null,2)+"\n",{flag:"wx"});
    console.log(JSON.stringify({handoffCases:passed.length,spawnCalls}));
}
main().catch(error=>{console.error(error);process.exitCode=1;});