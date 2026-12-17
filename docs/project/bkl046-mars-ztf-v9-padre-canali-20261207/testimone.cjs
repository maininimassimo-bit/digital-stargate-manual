"use strict";
const vm=require("node:vm");
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const assert=require("node:assert/strict");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
const sha=value=>crypto.createHash("sha256").update(value).digest("hex");
const opened=[],closed=[];
class Hash{
    static SHA256=1;
    hash(bytes){return {toHex:()=>sha(bytes)};}
}
const env=vm.createContext({CryptographicHash:Hash,ByteArray:{stringToUTF8:x=>Buffer.from(x,"utf8")}});
for(const f of ["ammissione.js","gaia_hooks.js","trasporto_scientifico.js"])
    vm.runInContext(fs.readFileSync(path.join(__dirname,f),"utf8"),env);
const library={openLocalPipe(endpoint){
    const fd=fs.openSync(endpoint,"r+");
    opened.push(endpoint);
    return {
        send(raw){fs.writeSync(fd,Buffer.from(raw,"ascii"));},
        receiveAcceptance(){
            function read(size){
                const bytes=Buffer.alloc(size);
                if(fs.readSync(fd,bytes,0,size,null)!==size)throw Error("PARENT_PIPE_CLOSED");
                return bytes.toString("ascii");
            }
            return read(parseInt(read(4),16));
        },
        close(){closed.push(endpoint);fs.closeSync(fd);}
    };
}};
const {config,scope}=input;
const plan=JSON.parse(fs.readFileSync(path.join(input.root,"piano-risolto.json"),"utf8"));
assert.equal(sha(fs.readFileSync(path.join(input.root,"avvio-native.js"))),input.startupSha256);
const wire=value=>value!==null && typeof value==="object" ?
    "{"+Object.keys(value).sort().map(key=>JSON.stringify(key)+":"+wire(value[key])).join(",")+"}":
    JSON.stringify(value);
function simple(endpoint,request){
    const pipe=library.openLocalPipe(endpoint);
    try{pipe.send(request);return pipe.receiveAcceptance();}
    finally{pipe.close();}
}
function stage(protocol,field,pin){
    const transport=env.bindScientificSupervisorTransport(pin,config.nonce,field,library,()=>true,protocol);
    const {operation,request,reservation,session,subjectSha256}=scope;
    const slot={operation,request,reservation,session,field};
    if(protocol==="SPFC"){
        slot.subjectSha256=subjectSha256;
        slot.inputSha256=plan.fields[field].spfc.inputFitsSha256;
    }else{
        slot.invocation=plan.fields[field].invocation;
    }
    try{return transport.request("readback",slot,{})===true;}
    finally{transport.close();}
}
let result=false,error=null,liveness=null;
try{
    const reply=simple(config.confirmation.endpoint,wire({schema:"BKL046_ZTF_HANDOFF_REQUEST_V1",scope,proof:input.proof}));
    assert.equal(sha(reply),config.confirmation.receiptSha256);
    liveness=env.bindZtfLiveAdmission(config.nonce,config.live_admission,scope,library);
    assert(liveness.assertCurrentAdmission(scope));
    const gaia=env.bindNativeGaiaHooks(scope,config.nonce,config.channels.gaia,library,()=>liveness.assertCurrentAdmission(scope));
    assert.equal(gaia.attestGaia(scope,{cones:Array(17).fill({})},"fixture Gaia").queryCones,17);
    assert.equal(simple(config.channels.xspd,"fixture-xspd"),"XSPD");
    assert(stage("SPFC","Orion",config.channels.spfc.Orion));
    assert(stage("IDENTITY","Orion",config.channels.identity.Orion));
    assert(stage("MARS","Orion",config.channels.mars.Orion));
    assert(stage("ORION","Orion",config.channels.orion));
    assert.equal(simple(config.channels.terminal,"ready-for-M20"),"START-M20");
    assert(stage("SPFC","M20",config.channels.spfc.M20));
    assert(stage("IDENTITY","M20",config.channels.identity.M20));
    assert(stage("MARS","M20",config.channels.mars.M20));
    liveness.close();
    result=true;
}catch(failed){error=failed.message;}
finally{
    if(liveness)try{liveness.close();}catch(_){}
}
assert.equal(opened.length,closed.length);
console.log(JSON.stringify({result,error,opened:opened.length,closed:closed.length}));