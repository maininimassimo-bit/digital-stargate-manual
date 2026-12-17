"use strict";
const {spawn}=require("node:child_process");
const {once}=require("node:events");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const c=require("node:crypto");
const {enter,OPERATION}=require("O:/BKL046-Drizzle-ingresso-R4-v1/ingresso.cjs");
const [python,out]=process.argv.slice(2);
const coordinator="K:/DigitalStarGate/pixinsight-coordination-20261114-r1";
const spec=JSON.parse(fs.readFileSync(path.join(__dirname,"protocollo.json")));
for(const [leaf,pin] of Object.entries(spec.pins))
    assert.equal(c.createHash("sha256").update(fs.readFileSync(path.join(__dirname,leaf))).digest("hex"),pin);
function read(file){return JSON.parse(fs.readFileSync(file));}
async function scenario(mode){
    const state=path.join(out,mode);
    fs.mkdirSync(state);
    let guardianEnded, spawned=0, reviewed=0;
    const active=path.join(state,"active.json");
    const approval={operation:OPERATION,arbApproved:true,rqApproved:mode!=="unsigned",deploymentAuthenticated:true};
    try{
        const result=await enter({python,
            checkAuthority(){
                reviewed++;
                if(mode==="authority-lost"&&reviewed>=3) return {...approval,rqApproved:false};
                return approval;
            },
            guardianFactory(exe,args,options){
                assert(args.includes(OPERATION)&&args.includes("--identity-v2"));
                const proc=spawn(exe,["-I","-S","-B",path.join(__dirname,"guardian.py"),"--guardian",coordinator,state],options);
                guardianEnded=once(proc,"close");
                return proc;
            },
            startParent(){
                assert(fs.existsSync(active),"a reservation must exist before spawn");
                spawned++;
                const proc=spawn(python,["-I","-S","-B",path.join(__dirname,"testimone.py"),state,mode],
                    {windowsHide:true,stdio:["pipe","pipe","pipe","pipe"]});
                proc.stderr.resume();
                return proc;
            },
            collectBinding(ack,guardian){
                const lease=read(active);
                assert.equal(lease.coordinatorPid,guardian.pid);
                return {operation:OPERATION,parentPid:ack.pid,parentCreationFiletime:ack.creationFiletime,
                    guardianPid:guardian.pid,operatorPid:ack.callerPid,reservation:lease.reservation,guardianCreationFiletime:ack.creationFiletime,
                    descriptorSha256:"b".repeat(64),subjectSha256:(mode==="foreign-subject"?"d":"a").repeat(64)};
            },
            checkExitEvidence(binding){
                const receipt=path.join(state,"parent-exit.json");
                if(!fs.existsSync(receipt)) return false;
                const saved=read(receipt);
                assert.equal(saved.schema,"BKL046_DRIZZLE_PARENT_EXIT_V1");
                assert.equal(saved.reservation,binding.reservation);
                assert.equal(saved.parentPid,binding.parentPid);
                assert.equal(saved.normalExitSha256,c.createHash("sha256").update(fs.readFileSync(path.join(state,"normal-exit.json"))).digest("hex"));
                return true;
            }});
        assert(mode==="success"&&result.released&&spawned===1);
        assert(!fs.existsSync(active));
        assert.equal((await guardianEnded)[0],0);
        return "released";
    }catch(error){
        const expected={unsigned:/review and deployment required/,"missing-exit-evidence":/parent failed/,"foreign-subject":/parent failed/,
            "parent-failed":/parent failed/,"authority-lost":/before R4 release/};
        assert.match(error.message,expected[mode]);
        if(guardianEnded) assert.equal((await guardianEnded)[0],3);
        assert.equal(spawned,mode==="unsigned"?0:1);
        assert.equal(fs.existsSync(active),mode!=="unsigned");
        return mode==="unsigned"?"before-reservation":"retained";
    }
}
(async()=>{
    fs.mkdirSync(out);
    const rows={};
    for(const mode of ["success","foreign-subject","missing-exit-evidence","parent-failed"])rows[mode]=await scenario(mode);
    const report={schema:"BKL046_DRIZZLE_PARENT_FD3_ISOLATED_TEST_V1",scenarios:rows,
        installedAdapter:true,guardianActualIsolated:true,authorityAndReceiptFixture:true,parentExitDigestVerified:true,
        admissionRequested:false,nativeExecutions:0,scientificClosures:0};
    fs.writeFileSync(path.join(out,"riepilogo.json"),JSON.stringify(report),{flag:"wx"});
    console.log(JSON.stringify(report));
})().catch(error=>{console.error(error);process.exitCode=1;});
