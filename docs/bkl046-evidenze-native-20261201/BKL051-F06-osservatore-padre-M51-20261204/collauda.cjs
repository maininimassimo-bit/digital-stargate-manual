"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const readline=require("node:readline");
const {spawn}=require("node:child_process");

const [python,candidate,root,report]=process.argv.slice(2);
const {sendAuthorityToOriginal}=require(path.join(candidate,"launcher","handoff.cjs"));
const operation="05664aa9514d4debb235d72284e00693";
const historic="3711a439a3db4040b7eb7cfcf1cd19e0";
const digest=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const promiseStart=(scriptArgs,fd4)=>{
    const child=spawn(python,["-I","-S","-B",path.join(__dirname,"padre.py"),...scriptArgs],
                      {windowsHide:true,stdio:fd4?["pipe","pipe","pipe","pipe","pipe"]:["pipe","pipe","pipe"]});
    const stderr=[];
    child.stderr.on("data",raw=>stderr.push(raw));
    const exited=new Promise((resolve,reject)=>{
        child.once("error",reject);
        child.once("close",(code,signal)=>resolve({code,signal}));
    });
    const read=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
    return {
        child,exited,
        send(row){child.stdin.write(JSON.stringify(row)+"\n");},
        async next(){
            let timer;
            try {
                const row=await Promise.race([read.next(),new Promise((_,reject)=>{
                    timer=setTimeout(()=>reject(Error("F06_OBSERVER_PIPE_TIMEOUT")),12000);
                })]);
                if(row.done)throw Error(Buffer.concat(stderr).toString()||"F06_OBSERVER_PIPE_END");
                return JSON.parse(row.value);
            } finally {clearTimeout(timer);}
        },
        async close(){
            child.stdio[4]?.destroy();
            child.stdin.end();
            let timer;
            try {
                await Promise.race([exited,new Promise((_,reject)=>{
                    timer=setTimeout(()=>{child.kill();reject(Error("F06_FIXTURE_CLEANUP"));},7000);
                })]);
            } finally {clearTimeout(timer);}
        }
    };
};

async function execute(mode){
    const fixture=path.join(root,mode);
    fs.mkdirSync(fixture);
    const state=path.join(fixture,"state-fixture");
    const guardian=promiseStart(["guardian",state,mode==="oldRecord"?historic:operation],false);
    let parent;
    try {
        const ready=await guardian.next();
        assert.equal(ready.status,"LEASE_READY");
        const reservation=ready.reservation;
        parent=promiseStart(["parent",state,candidate],true);
        const first=await parent.next();
        assert.equal(first.pid,parent.child.pid);
        guardian.send({command:"BIND_ORIGINAL",pid:parent.child.pid,creationFiletime:first.creationFiletime});
        const identity=await guardian.next();
        assert.deepEqual(identity,{status:"ORIGINAL_BOUND",pid:parent.child.pid,
                         creationFiletime:first.creationFiletime,callerPid:process.pid});
        const active=fs.readFileSync(path.join(state,"active.json"));
        const acquired=fs.readFileSync(path.join(state,reservation+"-acquired.json"));
        assert.deepEqual(active,acquired);
        const originalPath=path.join(state,reservation+"-original.json");
        if(mode==="wrongFullWidthTime"){
            const original=fs.readFileSync(originalPath,"utf8");
            assert.ok(original.includes(first.creationFiletime));
            fs.writeFileSync(originalPath,original.replace(first.creationFiletime,(BigInt(first.creationFiletime)+1n).toString()));
        }
        const original=fs.readFileSync(originalPath);
        const grant={operation:mode==="oldHandoff"?historic:operation,reservation,guardianPid:guardian.child.pid,
                     activeSha256:digest(active),originalSha256:mode==="wrongOriginalHash"?"a".repeat(64):digest(original)};
        const dummy=Object.fromEntries(["trust","arb","rq","owner","verifier"].map(key=>[key,Buffer.from(key+"-FIXTURE-NOT-VALID")]));
        if(mode==="oldHandoff"){
            assert.throws(()=>sendAuthorityToOriginal({child:parent.child,identity},grant,dummy),/F06_HANDOFF_GRANT_SCOPE/);
            parent.child.stdio[4].end();
        }else{
            await sendAuthorityToOriginal({child:parent.child,identity},grant,dummy);
        }
        const result=await parent.next();
        parent.child.stdin.end();
        const ended=await parent.exited;
        if(mode==="positive"){
            assert.equal(ended.code,0);
            assert.equal(result.status,"OBSERVED");
            assert.deepEqual(result.observation,{
                operation,reservation,parentPid:parent.child.pid,parentCreationFiletime:first.creationFiletime,
                guardianPid:guardian.child.pid,guardianCreationFiletime:result.observation.guardianCreationFiletime,
                operatorPid:process.pid,activeSha256:digest(active),originalSha256:digest(original)
            });
            assert.ok(BigInt(result.observation.guardianCreationFiletime)<=BigInt(first.creationFiletime));
            guardian.send({command:"RELEASE"});
            assert.deepEqual(await guardian.next(),{status:"LEASE_RELEASED"});
            assert.equal((await guardian.exited).code,0);
            assert.equal(fs.existsSync(path.join(state,"active.json")),false);
            const release=JSON.parse(fs.readFileSync(path.join(state,reservation+"-released.json")));
            assert.equal(release.parentExitCode,0);
            assert.equal(release.operation,operation);
            return {mode,result:"M51_ORIGINAL_OBSERVED",releasedAfterOriginalExit:true};
        }
        const expected={oldHandoff:"F06_HANDOFF_FRAME",oldRecord:"F06_R4_ACTIVE_SCOPE",
                        wrongFullWidthTime:"F06_R4_ORIGINAL_IDENTITY",wrongOriginalHash:"F06_R4_ORIGINAL_IDENTITY"}[mode];
        assert.deepEqual(result,{status:"REFUSED",reason:expected});
        assert.equal(ended.code,5);
        guardian.child.stdin.end();
        assert.notEqual((await guardian.exited).code,0);
        assert.deepEqual(fs.readFileSync(path.join(state,"active.json")),active);
        assert.equal(fs.existsSync(path.join(state,reservation+"-released.json")),false);
        return {mode,rejected:mode==="oldHandoff"?"F06_HANDOFF_GRANT_SCOPE":expected,reservationRetained:true};
    }finally{
        try{if(parent)await parent.close();}
        finally{await guardian.close();}
    }
}

async function main(){
    const cases=[];
    for(const mode of ["positive","oldHandoff","oldRecord","wrongFullWidthTime","wrongOriginalHash"])
        cases.push(await execute(mode));
    fs.writeFileSync(report,JSON.stringify({cases,canonicalAdmission:false,nativeExecutions:0},null,2)+"\n",{flag:"wx"});
    console.log(JSON.stringify({scenarios:cases.length}));
}
main().catch(error=>{console.error(error);process.exitCode=1;});