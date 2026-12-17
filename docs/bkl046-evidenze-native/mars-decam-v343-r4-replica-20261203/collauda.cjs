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
const vm=require("node:vm");
const core="K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1";
const code=path.join(core,"coordinator.py");
const state=path.join(work,"state-replica");
const canonicalActive=path.join(core,"state","active.json");
const before=sha(fs.readFileSync(canonicalActive));
const adapterPath=path.join(core,"original-parent-adapter.cjs");
const adapter=fs.readFileSync(adapterPath);
assert.equal(sha(adapter),"2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2");
assert.equal(sha(fs.readFileSync(code)),"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335");
assert.equal(sha(fs.readFileSync(probe)),"2dcefffbf3c83c5dcd3fb26ad020f05a651f6221abe0490c474bf4c7675046fb");
assert.equal(sha(fs.readFileSync(path.join(root,"launcher","sessione.cjs"))),
    "d1214446d70a7eee5f803a6a5f7ce8b96a992ac8a55a18bcfc2135f009a73f88");
const guardCode=[
    "from pathlib import Path",
    "import hashlib,sys",
    "entry,state=map(Path,sys.argv[1:3])",
    "raw=entry.read_bytes()",
    "assert hashlib.sha256(raw).hexdigest()=='d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335'",
    "assert state.is_absolute() and state.drive.upper()=='O:' and state.name=='state-replica'",
    "assert state.parent.name.startswith('MARS-v343-fixture-R4-') and not state.exists()",
    "mods={'__name__':'replica_guard','__file__':str(entry)}",
    "exec(compile(raw,str(entry),'exec'),mods)",
    "assert state!=mods['STATE']",
    "sys.exit(mods['serve']('BKL-046',sys.argv[3],state=state))"
].join("\n");
let guard, guardDone, original, originalDone;
function completion(child){
    return new Promise((resolve,reject)=>{
        child.once("error",reject);
        child.once("close",(code,signal)=>resolve({code,signal}));
    });
}
const moduleObject={exports:{}};
vm.compileFunction(adapter.toString("utf8"),["require","module"],{filename:adapterPath})(name=>{
    if(name==="node:path")return path;
    assert.equal(name,"node:child_process");
    return {spawn(exe,args,options){
        assert.equal(exe,python);
        assert.equal(guard,undefined);
        assert.deepEqual(args,["-I","-S","-B",core.replaceAll("\\","/")+"/coordinator.py",
                              "--milestone","BKL-046","--operation",op,"--guardian","--identity-v2"]);
        guard=cp.spawn(exe,["-I","-S","-B","-c",guardCode,code,state,op],options);
        guardDone=completion(guard);
        return guard;
    }};
},moduleObject);
(async()=>{
    const receipt=path.join(work,"accepted.json");
    let stderr="";
    try {
        const low=await moduleObject.exports.startOriginal({identityProtocol:"DSG_PARENT_IDENTITY_FD3_V2",
            milestone:"BKL-046",operation:op,python,start(){
                original=cp.spawn(python,["-I","-S","-B","-c",witness,parent,parentPin,deploymentPath,deploymentSha256,receipt],
                                {windowsHide:true,stdio:["pipe","pipe","pipe","pipe"]});
                original.stderr.setEncoding("utf8").on("data",n=>stderr+=n);
                originalDone=completion(original);
                return original;
            }});
        const activePath=path.join(state,"active.json");
        const active=fs.readFileSync(activePath), held=JSON.parse(active), reservation=held.reservation;
        assert.equal(held.coordinatorPid,guard.pid);
        const acquiredPath=path.join(state,reservation+"-acquired.json");
        const originalPath=path.join(state,reservation+"-original.json");
        const owned=fs.readFileSync(originalPath);
        assert.ok(active.equals(fs.readFileSync(acquiredPath)));
        // FILETIME is an integer in the stored record and can exceed JS safe precision.
        const match=/"creationFiletime"\s*:\s*([0-9]+)/.exec(owned.toString("utf8"));
        assert.ok(match);
        const ack=low.identity;
        assert.equal(ack.pid,original.pid);
        assert.equal(ack.callerPid,process.pid);
        assert.equal(ack.creationFiletime,match[1]);
        assert.equal(JSON.parse(owned).pid,original.pid);
        assert.equal(JSON.parse(owned).callerPid,process.pid);
        const scope={operation:op,reservation,session,originalParentPid:original.pid,originalParentFiletime:ack.creationFiletime};
        const grant={operation:op,reservation,guardianPid:guard.pid,milestone:"BKL-046",
                     activeSha256:sha(active),originalSha256:sha(owned)};
        const directory=path.join(storageRoot,reservation);
        fs.mkdirSync(directory);
        await assert.rejects(low.release(),/ORIGINAL_NOT_INTACT_AND_SUCCESSFULLY_EXITED/);
        const client=connect({lease:{child:original,scope,grant,ack,operator:{pid,session,creationFiletime}},
            deploymentSha256,reviewedUi:observedUi,directory,authority:{},
            issueStartPacket:()=>assert.fail("no native start expected"),issueClosePacket:()=>assert.fail("no close expected"),
            verifyNativeIdentity:()=>false,verifySession:()=>false,recordProof:()=>assert.fail("no science outcome")});
        assert.deepEqual(await originalDone,{code:0,signal:null},stderr);
        const result=JSON.parse(fs.readFileSync(receipt));
        assert.equal(result.materialsVerified,true);
        assert.equal(result.reservation,reservation);
        assert.equal(result.creationFiletime,ack.creationFiletime);
        await assert.rejects(client.release(),/GAIA_SESSION_RELEASE_UNPROVEN/);
        // Only the isolated R4 transport is exercised here. This does not act
        // through the production outcome/release path.
        assert.equal((await low.release()).status,"LEASE_RELEASED");
        assert.deepEqual(await guardDone,{code:0,signal:null});
        const released=fs.readFileSync(path.join(state,reservation+"-released.json"));
        assert.equal(JSON.parse(released).parentExitCode,0);
        assert.equal(JSON.parse(released).reservation,reservation);
        assert.ok(!fs.existsSync(activePath) && active.equals(fs.readFileSync(acquiredPath)));
        assert.equal(sha(fs.readFileSync(canonicalActive)),before);
        const out={schema:"BKL046_MARS_DECAM_V343_R4_REPLICA_FD3_V1",parentSha256:parentPin,observer:result,
            coordinatorId:guard.pid,acquiredSha256:sha(active),originalSha256:sha(owned),
            replicaReleaseSha256:sha(released),earlyAdapterReleaseRefused:true,
            nativeSessionReleaseWithoutOutcomeRefused:true,replicaTransportReleaseConfirmed:true,
            canonicalActiveUnchanged:true,canonicalAdmission:false,nativeStarted:false};
        for(const [name,value] of [["acquired-replica.json",active],["original-replica.json",owned],["released-replica.json",released],
            ["riscontro.json",JSON.stringify(out,null,2)+"\n"]]) fs.writeFileSync(path.join(work,name),value,{flag:"wx"});
    }finally{
        if(guard&&guard.exitCode===null&&guard.signalCode===null)guard.stdin.end();
        if(original&&original.exitCode===null&&original.signalCode===null)original.stdin.end();
    }
})().catch(err=>{console.error(err);process.exitCode=1;});

