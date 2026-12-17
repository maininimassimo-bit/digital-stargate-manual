"use strict";

const fs=require("node:fs");
const {openWithTerminalCustody}=require("./ponte.cjs");
const {bindClaimStore}=require("./consumo.cjs");
const {openClaimAuthority}=require("./autorita.cjs");
const cap=65536;
const issuing=process.argv[2]==="--issuer";
const claimOnly=process.argv[2]==="--claim-only";
if(process.argv.length>((issuing||claimOnly)?3:2))throw Error("ZTF_BRIDGE_MODE");
const claimActions=new Set(["configure","acquire","bindClaim","shutdown"]);
let pending=Buffer.alloc(0);
let callbackId=0;
let clientSequence=0;
let current=null;
let bridge=null;
let end=false;
let joined=false;

function send(value){
    const raw=Buffer.from(JSON.stringify(value)+"\n","utf8");
    if(raw.length>cap)throw Error("ZTF_BRIDGE_FRAME_SIZE");
    let offset=0;
    while(offset<raw.length){
        const sent=fs.writeSync(1,raw,offset,raw.length-offset);
        if(sent<1)throw Error("ZTF_BRIDGE_FRAME_WRITE");
        offset+=sent;
    }
}
function receive(){
    for(;;){
        const index=pending.indexOf(10);
        if(index!==-1){
            const raw=pending.subarray(0,index);
            pending=pending.subarray(index+1);
            if(!raw.length || raw.length>=cap)throw Error("ZTF_BRIDGE_FRAME_SIZE");
            return JSON.parse(raw.toString("utf8"));
        }
        if(pending.length>=cap)throw Error("ZTF_BRIDGE_FRAME_SIZE");
        const block=Buffer.alloc(4096);
        const count=fs.readSync(0,block,0,block.length,null);
        if(count===0)throw Error("ZTF_BRIDGE_EOF");
        pending=Buffer.concat([pending,block.subarray(0,count)]);
    }
}
function callback(name,...args){
    const id=++callbackId;
    send({sequence:clientSequence,callback:name,callbackId:id,args});
    const answer=receive();
    if(answer.sequence!==clientSequence || answer.callbackId!==id || answer.ok!==true)
        throw Error("ZTF_BRIDGE_CALLBACK");
    return answer.result;
}
function exactKeys(value,keys){
    if(!value || Object.keys(value).sort().join()!==keys.slice().sort().join())
        throw Error("ZTF_BRIDGE_FIELDS");
}
function decode(value){
    if(typeof value!=="string" || value.length===0 || value.length>32768)throw Error("ZTF_BRIDGE_PACKET");
    const buffer=Buffer.from(value,"base64");
    if(buffer.toString("base64")!==value)throw Error("ZTF_BRIDGE_PACKET");
    return buffer;
}
function configure(details){
    const raw=["trustRaw","subjectRaw","arbRaw","rqRaw","enrollmentRaw","ownerRaw","installedDescriptorRaw"];
    const pins=["trustSha256","subjectSha256","installedLauncherSha256","installedPixInsightSha256",
        "installedR4ManifestSha256","installedEvidenceSha256"];
    if(!claimOnly) pins.push("validatedLaunchBindingSha256");
    exactKeys(details,[...raw,...pins,"claimDirectory","claimIdentity"]);
    const settings=Object.fromEntries(raw.map(name=>[name,decode(details[name])]));
    for(const name of pins)settings[name]=details[name];
    const claimStore=bindClaimStore(details.claimDirectory,details.claimIdentity);
    if(claimOnly){
        bridge=Object.freeze({authority:openClaimAuthority({...settings,claimStore,
            readReservation:()=>callback("reservation")})});
        return;
    }
    const vault=issuing?{
        signInsideVault:raw=>decode(callback("vaultSignature",raw.toString("base64"))),
        signPlanInsideVault:raw=>decode(callback("planVaultSignature",raw.toString("base64")))
    }:{};
    bridge=openWithTerminalCustody({...settings,...vault,claimStore,
        readReservation:()=>callback("reservation"),
        readOriginal:()=>callback("originalWindow",current),
        verifyExit:proof=>callback("exitProof",proof),
        readPreparedStart:()=>callback("preparedStart"),
    },{
        readCustodied:()=>callback("transcript"),
        assertCurrent:(scope,original)=>callback("terminalCurrent",scope,original)
    });
}
while(!end){
    let frame;
    try{
        frame=receive();
        exactKeys(frame,["sequence","action","args"]);
        if(frame.sequence!==++clientSequence || !Array.isArray(frame.args))
            throw Error("ZTF_BRIDGE_SEQUENCE");
        const {action,args}=frame;
        const counts={configure:1,acquire:0,bindClaim:1,joinClaim:2,start:2,consumeStart:2,bindTranscript:1,
                      close:2,consumeClose:2,release:1,issue:1,issuePlan:1,shutdown:0};
        if(!Object.hasOwn(counts,action)||args.length!==counts[action])throw Error("ZTF_BRIDGE_ACTION");
        if(claimOnly&&!claimActions.has(action))throw Error("ZTF_BRIDGE_CLAIM_ONLY_ACTION");
        if(!bridge && action!=="configure")throw Error("ZTF_BRIDGE_CONFIGURATION");
        let result;
        switch(action){
        case "configure":
            if(bridge || args.length!==1)throw Error("ZTF_BRIDGE_CONFIGURATION");
            configure(args[0]);result=true;break;
        case "acquire":
            if(issuing)throw Error("ZTF_BRIDGE_MODE");
            result=bridge.authority.acquire();break;
        case "bindClaim":
            if(issuing)throw Error("ZTF_BRIDGE_MODE");
            result=bridge.authority.bindClaim(args[0]);break;
        case "joinClaim":
            result=bridge.authority.joinClaim(...args);joined=true;break;
        case "start": if(!joined||issuing)throw Error("ZTF_BRIDGE_CLAIM");result=bridge.authority.start(args[0],decode(args[1]));break;
        case "consumeStart": result=bridge.authority.consumeStart(...args);break;
        case "bindTranscript": result=bridge.bindTranscript(args[0]);break;
        case "close": current=args[0];result=bridge.authority.close(current,decode(args[1]));break;
        case "consumeClose": current=args[1];result=bridge.authority.consumeClose(...args);break;
        case "release": result=bridge.authority.release(args[0]);break;
        case "issuePlan":
            if(!issuing||!joined)throw Error("ZTF_BRIDGE_CLAIM");
            result=bridge.authority.issuePlan(args[0]).toString("base64");break;
        case "issue":
            if(!issuing||!joined)throw Error("ZTF_BRIDGE_CLAIM");
            current=args[0];
            result=bridge.authority.issue(current).toString("base64");break;
        case "shutdown": result=true;end=true;break;
        default: throw Error("ZTF_BRIDGE_ACTION");
        }
        send({sequence:clientSequence,ok:true,result});
    }catch(error){
        const reason=typeof error.message==="string" && /^[A-Z0-9_]{3,128}$/.test(error.message)?
            error.message:"ZTF_BRIDGE_REFUSED";
        send({sequence:clientSequence,ok:false,reason});
        end=true;
    }
}
