"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const crypto=require("node:crypto");
const root=process.argv[2];
const digest=x=>crypto.createHash("sha256").update(x).digest("hex");
const lock=JSON.parse(fs.readFileSync(path.join(__dirname,"protocollo.json")));
const moduleBytes=new Map(Object.entries(lock.sources).map(([leaf,row])=>{
    const data=fs.readFileSync(row.path);
    assert.equal(digest(data),row.sha256);
    return [leaf,data];
}));
const code=fs.readFileSync(path.join(__dirname,"candidato-fixture.js"));
const {createDrizzleOutputTransport}=require(lock.sources["transport.cjs"].path);
const gen=digest("fixture generation");
const handoffSha256=digest("published after helper start");
class ByteArray {
    constructor(raw){this.raw=Buffer.from(raw);}
    get length(){return this.raw.length;}
    at(i){return this.raw[i];}
    utf8ToString(){return this.raw.toString("utf8");}
    toBase64(){return this.raw.toString("base64");}
    static stringToUTF8(text){return new ByteArray(Buffer.from(text,"utf8"));}
    static fromBase64(text){return new ByteArray(Buffer.from(text,"base64"));}
}
const hash=raw=>digest(raw instanceof ByteArray?raw.raw:raw);
const spec={
    schema:"BKL046_PIPE_LAYOUT_SMOKE_V2",build:1719,expectedGeneration:gen,helperSha256:digest("test helper"),launchNonce:digest("test launch"),
    context:{reservation:"17d2152d-42ec-4628-a4e9-2a0c4b563cda",childPid:72,
        childCreationFiletime:"134391688979084669",descriptorSha256:digest("test descriptor"),
        bindingSha256:digest("test launch binding")},
    helper:{exe:"C:/Tools/node.exe",entry:"O:/BKL046-Drizzle-pipe-smoke-mock/endpoint.cjs",
        handoff:"O:/BKL046-Drizzle-pipe-smoke-mock/handoff.json"}
};
spec.pipeBinding={reservation:spec.context.reservation,pid:spec.context.childPid,
    creationFiletime:spec.context.childCreationFiletime,descriptorSha256:spec.context.descriptorSha256,
    bindingSha256:spec.context.bindingSha256};

function trial(name) {
    const folder=path.join(root,name);
    fs.mkdirSync(folder);
    const endpoint=createDrizzleOutputTransport({root:folder,binding:spec.pipeBinding,
                                                   readAuthority:()=>gen});
    const views=[];
    let starts=0, calls=0, close=0, requests=0, handoffs=0;
    class ExternalProcess {
        constructor(){this.tail=[];this.pid=29;this.exitCode=name==="bad-exit"?5:0;}
        start(exe,args){starts++;assert.equal(exe,spec.helper.exe);assert.deepEqual([...args],[spec.helper.entry,spec.helper.handoff,spec.launchNonce]);}
        waitForStarted(){return name!=="startup-timeout";}
        waitForDataAvailable(){return this.tail.length>0;}
        waitForDataWritten(){return true;}
        waitForFinished(){this.pid=0;return name!=="exit-timeout";}
        get stdout(){return new ByteArray(this.tail.shift()??[]);}
        get stderr(){return new ByteArray([]);}
        set standardInput(value){
            const request=JSON.parse(value);
            assert.equal(handoffs,1);assert.equal(request.seq,requests++);
            let ack;
            if(request.seq===0) {
                assert.deepEqual(request,{seq:0,action:"bootstrap",
                    proof:{file:spec.helper.handoff,sha256:handoffSha256},
                    directory:"O:/BKL046-Drizzle-pipe-smoke-mock"});
                ack={seq:0,ok:true,authorityGeneration:name==="foreign-generation"?"a".repeat(64):gen,
                    handoffSha256:name==="wrong-handoff-hash"?"a".repeat(64):handoffSha256};
            } else {
                const expected=["bootstrap","open","put","read"];
                assert.equal(request.action,expected[request.seq]);
                assert(request.action==="open" || request.args.leaf==="layout.f32le");
                ack=endpoint(Buffer.from(value.slice(0,-1),"ascii"));
            }
            this.tail=[Buffer.from(JSON.stringify(ack)+"\n","ascii")];
        }
        closeStandardInput(){close++;}
    }
    class ImageWindow {
        constructor(width,height,ch,bits,real,color,id){
            this.isNull=false;
            const raw=Buffer.alloc(12);
            this.mainView={fullId:id,beginProcess(){},endProcess(){},image:{
                width,height,numberOfChannels:ch,bitsPerSample:bits,isReal:real,
                setSamples(values){for(let j=0;j<3;j++)
                    raw.writeFloatLE(name==="invalid-layout"&&j===1?0:values[j],j*4);},
                pixelData:()=>raw}};
            views.push(this);
        }
        forceClose(){views.splice(views.indexOf(this),1);}
        static get windows(){return views;}
        static windowById(id){return views.find(item=>item.mainView.fullId===id);}
    }
    class DrizzleIntegration { executeGlobal(){calls++;throw Error("not a smoke action");}}
    const receiptDir=path.join(root,name+"-receipt");
    fs.mkdirSync(receiptDir);
    const receipt=path.join(receiptDir,"terminal.json");
    const markers=[];
    function scoped(leaf) {
        assert(leaf.startsWith(prefix));
        return path.join(receiptDir,path.basename(leaf));

    }
    const prefix="O:/BKL046-Drizzle-pipe-smoke-mock/";
    const File={
        exists:leaf=>fs.existsSync(scoped(leaf)),
        writeTextFile:(leaf,raw)=>{
            const terminal=leaf.endsWith("/terminal.json");
            fs.writeFileSync(scoped(leaf),raw+(terminal&&name==="bad-readback"?" ":""),{flag:"wx"});
            if(terminal) return;
            const request=JSON.parse(raw);
            assert.equal(request.launchNonce,spec.launchNonce);
            assert.equal(request.descriptorSha256,spec.context.descriptorSha256);
            const {action,payload,sequence}=request;
            let value;
            switch(action) {
                case "boot": value=spec;break;
                case "verify-process": value=name!=="no-authority";break;
                case "helper-handoff": value=host.awaitHelperHandoff(spec.context,payload.pid,
                    payload.helperSha256,payload.nonce,5000);break;
                default: assert.fail(action);
            }
            fs.writeFileSync(path.join(receiptDir,"supervisor-"+sequence+"-response.json"),
                JSON.stringify({sequence,requestSha256:name==="wrong-supervisor-hash"?"0".repeat(64):digest(raw),
                    ok:true,value}),{flag:"wx"});
        },
        readFile:leaf=>new ByteArray(fs.readFileSync(scoped(leaf)))
    };
    if(name==="terminal-collision") fs.writeFileSync(receipt,"preexisting");
    const realm=vm.createContext({ExternalProcess,ImageWindow,DrizzleIntegration,ByteArray,Uint8Array,File,console:{writeln:value=>markers.push(value),flush(){}},
        System:{msleep:()=>assert.fail("unexpected fixture wait")},CryptographicHash:class{hash(value){return {toHex:()=>hash(value)};}},
        Float32Array,CoreApplication:{versionBuild:1719},UndoFlag_NoSwapFile:4294967295,Rect:class{}});
    const owned=new Map();
    const host={
        verifyPrerequisites:()=>name!=="no-authority",verifyProcess:()=>true,
        awaitHelperHandoff(context,pid,codePin,nonce,timeout){
            assert.equal(starts,1);
            assert.equal(requests,0);
            assert.equal(context,spec.context);
            assert.equal(pid,29);
            assert.equal(codePin,spec.helperSha256);
            assert.equal(nonce,spec.launchNonce);
            assert.equal(timeout,5000);
            handoffs++;
            if(name==="missing-handoff") return null;
            return {
                helperPid:name==="foreign-helper"?31:pid,
                helperCreationFiletime:"134391688979084671",
                launchNonce:name==="old-launch"?"f".repeat(64):nonce,
                reservation:name==="foreign-reservation"?"foreign":context.reservation,
                descriptorSha256:context.descriptorSha256,
                generation:gen,sha256:handoffSha256,helperReadySha256:digest("verified Windows announcement")
            };
        },hash,
        bindView:(context,id,view)=>{owned.set(id,view);return "owned-sentinel";},
        sameView:(context,id,token,view)=>owned.get(id)===view
    };
    const run=()=>vm.runInContext(code.toString("utf8").replace(/^#engine[^\n]*\n/,""),realm);
    let result;
    if(name==="success"){
        const receipt=run();
        assert.equal(receipt.layout.bytes,12);
        assert.equal(receipt.helperPid,29);
        assert.equal(receipt.handoffSha256,handoffSha256);
        assert.equal(receipt.helperExitCode,0);
        assert.equal(markers.length,1);
        fs.writeFileSync(path.join(receiptDir,"console.log"),markers[0]+"\n",{flag:"wx"});
        assert.deepEqual(fs.readdirSync(folder),["layout.f32le"]);
        assert.equal(receipt.releaseAuthorized,false);
        assert.equal(receipt.drizzleIntegrationCalls,0);
        result="LAYOUT_ONLY";
    } else {
        assert.throws(run);
        assert.equal(views.length,name==="invalid-layout"?1:0);
        const written=["bad-exit","exit-timeout","bad-readback"].includes(name);
        assert.equal(fs.existsSync(path.join(folder,"layout.f32le")),written);
        result="STOPPED";
    }
    assert.equal(calls,0);
    if(["foreign-helper","missing-handoff","old-launch","foreign-reservation"].includes(name)) assert.equal(requests,0);
    if(["foreign-generation","wrong-handoff-hash"].includes(name)) assert.equal(requests,1);
    assert.equal(starts,["no-authority","terminal-collision","wrong-supervisor-hash"].includes(name)?0:1);
    assert.equal(close,["no-authority","terminal-collision","wrong-supervisor-hash"].includes(name)?0:1);
    if(name!=="success") assert.equal(markers.length,0);
    if(name==="terminal-collision") assert.equal(fs.readFileSync(receipt,"utf8"),"preexisting");
    return {result,starts,drizzleIntegrationCalls:calls};
}
const scenarios={};
for(const name of ["success","no-authority","startup-timeout","foreign-helper","missing-handoff","old-launch","foreign-reservation","invalid-layout","bad-exit","exit-timeout","foreign-generation","wrong-handoff-hash","terminal-collision","bad-readback","wrong-supervisor-hash"])
    scenarios[name]=trial(name);
console.log(JSON.stringify({schema:"BKL046_FROZEN_PJSR_CANDIDATE_MOCK_V1",entrySha256:digest(code),clientSha256:digest(moduleBytes.get("client.js")),scenarios,
    simulatedPjsr:true,realLocalStorage:true,scientificClosures:0,nativeExecutions:0,
    admissionRequested:false,executableReviewed:false}));
