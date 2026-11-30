"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const crypto=require("node:crypto");
const staged=process.argv[2];
const hash=x=>crypto.createHash("sha256").update(x).digest("hex");
const factoryRaw=fs.readFileSync(path.join(staged,"factory.js"));
const source=fs.readFileSync(path.join(__dirname,"worker.js"));
const sandbox=vm.createContext({});
vm.runInContext(factoryRaw.toString("utf8"),sandbox);
vm.runInContext(source.toString("utf8"),sandbox);
const run=sandbox.runCenteredDrizzleBatch;
const bindingPath=path.join(staged,"inputs","binding.json");
const bindingRaw=fs.readFileSync(bindingPath,"utf8");
const binding=JSON.parse(bindingRaw);
assert.equal(hash(bindingRaw),"960c0ecbf0e85421dd09690b00b2e938c7bac25090679e79eea41e28726491d4");
assert.equal(hash(factoryRaw),"8cee7f6065bfbbf9f7570497cb5e71924399f4424cc050c1e1dc71e9523920d6");
const context={reservation:"mock-drizzle",childPid:201,childCreationFiletime:"123456789000000001",
    bindingSha256:hash(bindingRaw),descriptorSha256:hash("mock descriptor")};
function scenario(name) {
    const evidence=new Map();
    const events=[];
    const first="identity-a-float32";
    let calls=0;
    let views=name==="foreign-view"?["foreign"]:[];
    if (name==="replay") evidence.set("attempt.json","previous");
    const input=name==="input-drift"?binding.arms[0].typedInputPath:null;
    const read=leaf=>{
        if (evidence.has(leaf)) return evidence.get(leaf);
        if (leaf===input) return "altered";
        return fs.readFileSync(leaf,leaf.endsWith(".json")?"utf8":null);
    };
    const packet=JSON.parse(read(binding.arms[0].boundPacketPath));
    class MockDrizzle {
        constructor() {
            for (const key of Object.keys(packet))
                if (!key.endsWith("Symbol")) this[key]=null;
            this.kernelFunction=null;
            this.onError=null;
        }
        toSource() {return "mock readback";}
        executeGlobal() {
            calls++;
            events.push("call");
            this.integrationImageId="sample";
            this.weightImageId="weight";
            views=["sample","weight"];
            if (name==="unknown-view") views.push("other");
            return name!=="false-result";
        }
    }
    MockDrizzle.Kernel_Square=0;
    MockDrizzle.Abort=1;
    const runtime={
        build:1719,Process:MockDrizzle,views:()=>views.slice(),
        stopRequested:()=>name==="stop" && calls===1,
        capture:(id,leaf)=>{
            const data=Buffer.alloc(16384);
            evidence.set(leaf,data);
            events.push("capture");
            return {encoding:"Float32LE",geometry:[64,64,1],bytes:data.length,
                sha256:name==="wrong-plane"?hash("changed"):hash(data)};
        },
        closeOwned:id=>{
            events.push("close");
            views=views.filter(view=>view!==id);
        }
    };
    const deps={runtime,factory:sandbox.prepareCenteredDrizzleParameters,
        authority:{verify:()=>name!=="denied" && !(name==="lost-authority" && calls>0)},
        io:{read,hash,size:x=>x.length,exists:leaf=>evidence.has(leaf),
            writeOnce:(leaf,data)=>{
                assert(!evidence.has(leaf));
                if (name==="receipt-write" && leaf===first+".outputs.json") throw Error("mock storage error");
                evidence.set(leaf,data);
                events.push(leaf);
            }}};
    const early=["denied","foreign-view","replay","input-drift"];
    if (early.includes(name)) {
        assert.throws(()=>run(binding,context,deps));
        assert.equal(calls,0);
        assert(!evidence.has("terminal.json"));
        return {state:"REFUSED_BEFORE_EXECUTION",calls};
    }
    const terminal=run(binding,context,deps);
    assert.equal(JSON.parse(evidence.get("terminal.json")).context.reservation,context.reservation);
    assert.equal(terminal.attempted,calls);
    if (name==="success" || name==="stop") {
        const planned=name==="success"?8:1;
        assert.equal(calls,planned);
        assert.equal(terminal.completed,planned);
        assert.equal(terminal.viewsRemaining,0);
        assert.equal(terminal.state,name==="success"?"OUTPUTS_RETAINED_FOR_POSTEXIT_AUDIT":"STOPPED_BETWEEN_ARMS");
        assert(events.indexOf(first+".outputs.json") < events.indexOf("close"));
    } else {
        assert.equal(calls,1);
        assert.equal(terminal.completed,0);
        assert.equal(terminal.state,"STOPPED_RETAINED_NO_RETRY");
        assert(terminal.viewsRemaining>=2);
        assert(!events.includes("close"));
    }
    return {state:terminal.state,calls};
}
const results={};
for (const name of ["success","stop","denied","foreign-view","replay","input-drift",
    "false-result","unknown-view","wrong-plane","lost-authority","receipt-write"])
    results[name]=scenario(name);
console.log(JSON.stringify({schema:"BKL046_CENTERED_DRIZZLE_WORKER_MOCK_V1", workerSha256:hash(source),
    factorySha256:hash(factoryRaw),bindingSha256:hash(bindingRaw),results,nativeExecutions:0,
    liveCustodyAdapterQualified:false,admissionRequested:false,scientificClosures:0}));
