"use strict";
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const vm=require("node:vm");
const inputs=JSON.parse(fs.readFileSync(0,"utf8"));
function execute(input){
let contacts=0,frames=0;
class FakeHash {
    static SHA256=1;
    hash(bytes){return {toHex:()=>crypto.createHash("sha256").update(bytes).digest("hex")};}
}
const runtime=vm.createContext({CryptographicHash:FakeHash,ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")}});
for(const source of ["spfc_trasporto.js","spfc_hooks.js","verifica_dn.js"])
    vm.runInContext(fs.readFileSync(path.join(__dirname,source),"utf8"),runtime);
const io={openLocalPipe(address){
    contacts++;
    const fd=fs.openSync(address,"r+");
    return {send(raw){
        frames++;
        const value=input.mode==="changedChunk"&&frames===2?" "+raw.slice(1):raw;
        fs.writeSync(fd,Buffer.from(value,"ascii"));
    },receiveAcceptance(){
        function read(size){
            const data=Buffer.alloc(size);
            if(fs.readSync(fd,data,0,size,null)!==size)throw Error("SPFC_PIPE_CLOSED");
            return data.toString("ascii");
        }
        const raw=read(parseInt(read(4),16));
        return input.mode==="fakeReceipt"?JSON.stringify({...JSON.parse(raw),token:"0".repeat(64)}):raw;
    },close(){fs.closeSync(fd);}};
}};
const supervisor=runtime.bindSpfcSupervisorTransport(input.pin,input.nonce,input.plan.field,io,()=>true);
const hooks=runtime.bindNativeSpfcHooks(input.scope,input.plan.field,input.plan,supervisor);
let result=null,error=null;
try{
    if(input.mode==="badOrder")
        supervisor.request("hold",{...input.scope,field:input.plan.field,inputSha256:input.plan.inputFitsSha256},
           {path:input.plan.outputXisf});
    if(input.mode==="foreignScope")
        supervisor.request("reference",{...input.scope,request:"foreign",field:input.plan.field,
            inputSha256:input.plan.inputFitsSha256},{input:input.plan.inputFits});
    if(hooks.assertReferencePins(input.plan)!==true)throw Error("REFERENCE");
    hooks.assertAdmittedInput(input.plan,input.plan.inputFits);
    function exportProfile(phase) {
        const number=input.plan.field==="Orion"?1:2;
        const output=path.join(input.root,"stage-"+number+"-"+phase+"-spfc.xspd");
        if(input.mode==="noExport" && phase==="before")return;
        const source=input.mode==="qeChanged" && phase==="after" ? input.sources.altered : input.sources.regenerated;
        fs.copyFileSync(source,output,fs.constants.COPYFILE_EXCL);
    }
    exportProfile("before");
    hooks.assertEffectiveSpectra(input.plan,input.plan);
    const start=hooks.mark("SPFC_CALIBRATION_START");
    const end=hooks.mark("SPFC_CALIBRATION_END");
    exportProfile("after");
    hooks.assertEffectiveSpectra(input.plan,input.plan);
    hooks.assertFreshOutput(input.plan,input.plan.outputXisf);
    fs.copyFileSync(input.sources.baseline,input.plan.outputXisf,fs.constants.COPYFILE_EXCL);
    const held=hooks.holdSavedOutput(input.plan,input.plan.outputXisf);
    const reread=hooks.mark("SPFC_XISF_READBACK");
    const observation={...input.observation,startOrdinal:start,endOrdinal:end,
        xisfReadback:{...input.observation.xisfReadback,endOrdinal:input.mode==="badOrdinal"?reread+1:reread}};
    result=hooks.publishSpfcObservation(input.plan,held,observation);
    held.close();
}catch(failed){error=failed.message;}
finally{supervisor.close();}
const hostVerified=result!==null &&
    runtime.verifyZtfSpfcReadback({...input.plan,orientationPolicy:{maxArcsec:1e-6}},result)===true;
return {contacts,frames,result,error,hostVerified};
}
const results=[];
for(const input of inputs){
    const row=execute(input);
    results.push(row);
    if(row.error)break;
}
console.log(JSON.stringify(results));
