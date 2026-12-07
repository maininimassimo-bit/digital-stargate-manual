"use strict";

const assert=require("node:assert/strict");
const fs=require("node:fs");
const crypto=require("node:crypto");
const path=require("node:path");
const [directory,mode]=process.argv.slice(2);
const {bindZtfSpectralExports}=require("./esporta.js");
const {configureZtfWorkingXspd}=require("./profilo.js");
const hashBytes=value=>crypto.createHash("sha256").update(value).digest("hex");
const io={exists:fs.existsSync,size:leaf=>fs.statSync(leaf).size,read:fs.readFileSync,hashBytes};
const reservation=path.basename(directory);
const prefix=directory.replace(/\\/g,"/")+"/";
const fragment=prefix+"ztf-fragment.xspd";
const scope={operation:"BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC",request:"fixture",reservation,
    session:2,subjectSha256:"1".repeat(64)};
const plan={scope,launchDescriptorSha256:"2".repeat(64),nonce:"3".repeat(32),
    fields:{Orion:{invocation:"orion-fixture"},M20:{invocation:"m20-fixture"}},
    xspd:{slot:221,reservation,directory:prefix,fragment,fragmentSha256:hashBytes(io.read(fragment))}};
const lookup={baseline:"factory.xspd",merged:"merged.xspd",altered:"altered.xspd"};
let merged=false;
class Filter {
    static Task_ExportXML=1;
    static Task_MergeXML=2;
    executeGlobal(){
        if(this.task===Filter.Task_MergeXML){
            assert.equal(this.path,fragment);
            merged=true;
            return true;
        }
        assert.equal(this.task,Filter.Task_ExportXML);
        const altered=mode==="qeDrift" && this.path.endsWith("stage-2-after-spfc.xspd");
        const selected=merged ? altered?"altered":"merged" : "baseline";
        fs.writeFileSync(this.path,fs.readFileSync(prefix+lookup[selected]),{flag:"wx"});
        return true;
    }
}
function rpc(name,data){
    fs.writeSync(1,JSON.stringify({name,...data})+"\n");
    const chars=[], byte=Buffer.alloc(1);
    while(true){
        if(fs.readSync(0,byte,0,1,null)!==1 || chars.length>=8192) throw Error("XSPD_TEST_PIPE");
        if(byte[0]===10) break;
        chars.push(byte[0]);
    }
    const reply=JSON.parse(Buffer.from(chars).toString("utf8"));
    if(reply.error) throw Error(reply.error);
    return reply.result;
}
const supervisor={
    live(candidate){assert.deepEqual(candidate,scope);return true;},
    authorizeBaseline(candidate,before,input){return rpc("before",{scope:candidate,before,input});},
    approveProfile(candidate,before,after,input){return rpc("merged",{scope:candidate,before,after,input});},
    holdExport(binding,proposed){return rpc("export",{binding,proposed});},
};
const adapter=bindZtfSpectralExports(plan,{io,FilterManager:Filter,configure:configureZtfWorkingXspd,
    supervisor,remainsIsolated:(slot,id)=>slot===221&&id===reservation});
let status="accepted";
const accepted=[];
try{
    const profile=adapter.prepareSpectralProfile(scope);
    for(const [field,phase] of [["Orion","before"],["Orion","after"],["M20","before"],["M20","after"]]){
        const binding={...scope,field,phase,invocation:plan.fields[field].invocation,
            descriptorSha256:plan.launchDescriptorSha256,nonce:plan.nonce};
        accepted.push(adapter.readSpectralProfile(binding,profile).exportPin.objectId);
    }
}catch(error){
    status=error.message;
}
rpc("done",{status,accepted});
