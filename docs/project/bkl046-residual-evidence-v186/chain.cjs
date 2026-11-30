"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const readline=require("node:readline");
const {spawn}=require("node:child_process");
const {createHash}=require("node:crypto");
const {Worker,parentPort,isMainThread,workerData}=require("node:worker_threads");
const spec=JSON.parse(fs.readFileSync(path.join(__dirname,"protocollo.json")));
const sha=raw=>createHash("sha256").update(raw).digest("hex");
const emit=value=>process.stdout.write(JSON.stringify(value)+"\n");
const mode=process.argv[2]||"original";

function pinned(file,pin) {
    const raw=fs.readFileSync(file);
    assert.equal(sha(raw),pin);
    return raw;
}
function helper() {
    pinned(path.join(__dirname,"endpoint.cjs"),spec.endpointPin);
    const {serveLayoutSmoke}=require("./endpoint.cjs");
    emit({status:"NESTED_HELPER_READY",peerPid:process.ppid,helperPid:process.pid});
    serveLayoutSmoke(process.stdin,process.stdout,process).catch(err=>{
        process.stderr.write(String(err)+"\n");process.exitCode=37;
    }).finally(()=>process.stdin.destroy());
}
function bridge() {
    const {shared}=workerData;
    const words=new Int32Array(shared,0,4);
    const raw=new Uint8Array(shared,16);
    const processChild=spawn(process.execPath,[__filename,"helper"],{
        windowsHide:true,stdio:["pipe","pipe","pipe"]});
    let pending=false, banner=true;
    const replies=readline.createInterface({input:processChild.stdout,crlfDelay:Infinity});
    const set=(kind,data)=>{
        if(data.length>4096) data=Buffer.from("oversized helper response");
        raw.set(data);
        Atomics.store(words,1,data.length);
        Atomics.store(words,0,kind);
        Atomics.notify(words,0);
        pending=false;
    };
    replies.on("line",line=>{
        if(banner) {
            banner=false;
            parentPort.postMessage(JSON.parse(line));
        } else if(pending) {
            set(1,Buffer.from(line+"\n","ascii"));
        } else {
            set(2,Buffer.from("unsolicited"));
        }
    });
    processChild.stderr.on("data",bytes=>set(2,bytes));
    processChild.on("close",code=>{
        Atomics.store(words,3,code??127);
        Atomics.store(words,2,1);
        Atomics.notify(words,2);
        if(pending) set(2,Buffer.from("helper exited"));
        parentPort.close();
    });
    parentPort.on("message",sent=>{
        if(sent===null) {
            processChild.stdin.end();
        } else {
            assert(!pending);
            pending=true;
            processChild.stdin.write(sent);
        }
    });
}
class ByteArray {
    constructor(value){this.raw=Buffer.from(value);}
    get length(){return this.raw.length;}
    at(i){return this.raw[i];}
    toBase64(){return this.raw.toString("base64");}
    static stringToUTF8(text){return new ByteArray(Buffer.from(text,"utf8"));}
    static fromBase64(text){return new ByteArray(Buffer.from(text,"base64"));}
}
async function peer() {
    const shared=new SharedArrayBuffer(16+4096);
    const words=new Int32Array(shared,0,4);
    const raw=new Uint8Array(shared,16);
    const worker=new Worker(__filename,{workerData:{shared}});
    let closed=false;
    function close(){
        if(!closed) {closed=true;worker.postMessage(null);}
    }
    const incoming=(kind)=>{
        if(Atomics.load(words,0)!==kind) return new ByteArray([]);
        const data=new ByteArray(raw.slice(0,Atomics.load(words,1)));
        Atomics.store(words,0,0);
        return data;
    };
    const mock=new class {
        set standardInput(value){
            assert(!closed && Atomics.load(words,0)===0);
            worker.postMessage(value);
        }
        waitForDataWritten(){return !closed;}
        waitForDataAvailable(ms){
            if(Atomics.load(words,0)===0) Atomics.wait(words,0,0,ms);
            return Atomics.load(words,0)!==0;
        }
        get stdout(){return incoming(1);}
        get stderr(){return incoming(2);}
        closeStandardInput(){close();}
    };
    const hello=await new Promise((resolve,reject)=>{
        worker.once("message",resolve);
        worker.once("error",reject);
    });
    emit(hello);
    const parentIn=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
    const context=JSON.parse((await parentIn[Symbol.asyncIterator]().next()).value);
    try {
        const sources=spec.pjsrSources;
        const realm=vm.createContext({ByteArray});
        vm.runInContext(pinned(sources.client.path,sources.client.sha256).toString("utf8"),realm);
        const connect=realm.openCenteredDrizzlePipe;
        const wire=connect(mock,context.binding,context.generation,
            value=>sha(value instanceof ByteArray?value.raw:value),5000,context.bootstrap);
        const layout=Buffer.from("0000803f000000800000003e","hex");
        wire.writeOnce("layout.f32le",layout);
        const obtained=wire.read("layout.f32le");
        assert(obtained.raw.equals(layout));
        wire.close();
        if(Atomics.load(words,2)===0) Atomics.wait(words,2,0,5000);
        assert.equal(Atomics.load(words,2),1);
        assert.equal(Atomics.load(words,3),0);
        emit({status:"PJSR_CLIENT_LAYOUT_VERIFIED",sha256:sha(layout)});
    } catch(error) {
        close();
        emit({status:"PJSR_CLIENT_STOPPED",reason:String(error)});
        process.exitCode=37;
    } finally {
        parentIn.close();
        process.stdin.destroy();
    }
}
if(!isMainThread) bridge();
else if(mode==="helper") helper();
else if(mode==="peer") peer().catch(err=>{process.stderr.write(String(err));process.exitCode=1;});
else {
    const child=spawn(process.execPath,[__filename,"peer"],{
        windowsHide:true,stdio:["pipe","pipe","inherit"]});
    process.stdin.pipe(child.stdin);
    child.stdout.pipe(process.stdout,{end:false});
    child.on("close",code=>{process.exitCode=code??1;process.stdin.destroy();});
}
