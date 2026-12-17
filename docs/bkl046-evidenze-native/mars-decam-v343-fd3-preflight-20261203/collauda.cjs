'use strict';
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const cp=require("node:child_process");
const [root,work,python,probe]=process.argv.slice(2);
const {connect}=require(path.join(root,"launcher","sessione.cjs"));
const {canonicalBytes}=require(path.join(root,"launcher","protocollo.cjs"));
const parent=path.join(root,"parent","ingresso.py");
const witness=fs.readFileSync(probe,"utf8");
const manifest=JSON.parse(fs.readFileSync(path.join(root,"riscontro.json")));
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const parentPin=manifest.members["parent/ingresso.py"];
assert.equal(sha(fs.readFileSync(parent)),parentPin);
const inspect='import json,runpy,sys\np=runpy.run_path(sys.argv[1]);h=p["LiveProcess"](int(sys.argv[2]));\nwith h: print(json.dumps(h.observe()))';
const operator=JSON.parse(cp.execFileSync(python,["-I","-S","-B","-c",inspect,parent,String(process.pid)],
    {encoding:"utf8",timeout:10000}));
const {pid,session,creationFiletime}=operator;
const op="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001";
const storageRoot=path.join(work,"storage");
fs.mkdirSync(storageRoot);
const observedUi={imageSha256:"76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943",slot:221,
    title:"Fixture",windowClass:"Fixture"};
const deployment={schema:"DSG_DECAM_GAIA_PARENT_DEPLOYMENT_V1",host:"DSG-SHARED",operation:op,
    nodePath:process.execPath,nodeSha256:sha(fs.readFileSync(process.execPath)),observedUi,storageRoot,
    bootstrap:"O:\\BKL051-F06-bootstrap-compose-v1\\package",materials:root,
    profile:path.join(root,"riscontro-profilo-candidato.json")};
const deploymentPath=path.join(work,"deployment-fixture.json");
const raw=canonicalBytes(deployment);
fs.writeFileSync(deploymentPath,raw,{flag:"wx"});
const deploymentSha256=sha(raw);
const reservation="1af9e81e-390c-48af-a38a-2cb628d23826";
const directory=path.join(storageRoot,reservation);
fs.mkdirSync(directory);
async function test(label,alter){
    const receipt=path.join(work,label+".json");
    const child=cp.spawn(python,["-I","-S","-B","-c",witness,parent,parentPin,deploymentPath,deploymentSha256,receipt],
        {windowsHide:true,stdio:["pipe","pipe","pipe","pipe"]});
    let err="", buffer="";
    child.stderr.setEncoding("utf8").on("data",value=>err+=value);
    const done=new Promise((resolve,reject)=>{
        child.once("error",reject);
        child.once("close",(code,signal)=>resolve({code,signal}));
    });
    let watchdog;
    try{
        const fd3=await Promise.race([
            new Promise((resolve,reject)=>{
                child.stdio[3].setEncoding("ascii").on("data",part=>buffer+=part)
                  .once("end",()=>resolve(buffer));
                child.once("error",reject);
            }),
            new Promise((_,reject)=>watchdog=setTimeout(()=>reject(Error("FD3_DEADLINE")),10000))
        ]);
        const found=/^([0-9]+) ([1-9][0-9]{0,19})\n$/.exec(fd3);
        assert.ok(found,err);
        assert.equal(Number(found[1]),child.pid);
        const scope={operation:op,reservation,session,originalParentPid:child.pid,originalParentFiletime:found[2]};
        const ack={status:"ORIGINAL_BOUND",pid:child.pid,creationFiletime:found[2],callerPid:pid};
        const grant={operation:op,reservation,milestone:"BKL-046",guardianPid:2147483640,
                     activeSha256:"a".repeat(64),originalSha256:"b".repeat(64)};
        const lease={child,scope,grant,ack,operator:{pid,session,creationFiletime}};
        let client;
        if(alter){
            const fixture={scope,ack,grant,operator:lease.operator,guardianPid:grant.guardianPid,deploymentSha256};
            alter(fixture);
            child.stdin.end(JSON.stringify(fixture)+"\n");
        }else{
            client=connect({lease,deploymentSha256,reviewedUi:observedUi,directory,authority:{},
                 issueStartPacket:()=>assert.fail("no start expected"),issueClosePacket:()=>assert.fail("no close expected"),
                 verifyNativeIdentity:()=>false,verifySession:()=>false,recordProof:()=>assert.fail("no release expected")});
            await assert.rejects(client.release(),/GAIA_SESSION_RELEASE_UNPROVEN/);
        }
        const closed=await done;
        if(alter){
            assert.equal(closed.code,1,err);
            assert.ok(!fs.existsSync(receipt));
            return err;
        }
        assert.deepEqual(closed,{code:0,signal:null},err);
        const row=JSON.parse(fs.readFileSync(receipt));
        assert.equal(row.creationFiletime,found[2]);
        assert.equal(row.parentPid,child.pid);
        assert.equal(row.operatorPid,process.pid);
        assert.equal(row.session,session);
        assert.equal(row.reservation,reservation);
        assert.equal(row.materialsVerified,true);
        return row;
    }finally{
        clearTimeout(watchdog);
        if(child.exitCode===null&&child.signalCode===null)child.kill();
        await done;
    }
}
(async()=>{
    const positive=await test("accepted");
    for(const [name,error,mutate] of [
        ["wrongPid","GAIA_ENTRY_ORIGINAL_SCOPE",e=>e.scope.originalParentPid=1],
        ["wrongFiletime","GAIA_ENTRY_ACK_SCOPE",e=>e.ack.creationFiletime="1"],
        ["wrongDeployment","GAIA_ENTRY_HANDOFF_BINDING",e=>e.deploymentSha256="0".repeat(64)],
        ["wrongReservation","GAIA_ENTRY_GRANT_SCOPE",e=>e.grant.reservation="7a5a170c-7fbe-484c-b2b9-b58f08957760"]
    ])assert.match(await test(name,mutate),new RegExp("ValueError: "+error));
    const out={schema:"BKL046_MARS_DECAM_V343_FD3_HANDOFF_V1",parentSha256:parentPin,accepted:positive,
       wrongPidRefused:true,wrongFiletimeRefused:true,wrongReservationRefused:true,wrongDeploymentRefused:true,
       releaseBeforeOutcomeRefused:true,guardianSimulated:true,nativeStarted:false,canonicalAdmission:false};
    fs.writeFileSync(path.join(work,"riscontro.json"),JSON.stringify(out,null,2)+"\n",{flag:"wx"});
})().catch(err=>{console.error(err);process.exitCode=1;});
