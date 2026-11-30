"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { createHash } = require("node:crypto");
const [base,out,scenarioArg] = process.argv.slice(2);
const hash = data => createHash("sha256").update(data).digest("hex");
const pins = JSON.parse(fs.readFileSync(path.join(__dirname,"protocollo.json"))).pins;
const saved = (rel) => {
    const data = fs.readFileSync(path.join(base,rel));
    assert.equal(hash(data),pins[rel],rel);
    return data;
};
const sandbox = vm.createContext({Uint8Array});
for (const leaf of ["factory.js","worker.js","capture.js"])
    vm.runInContext(saved(Object.keys(pins).find(rel=>rel.endsWith("/"+leaf))).toString("utf8"),sandbox);
const bindingKey = "BKL046-Drizzle-centering-binding-v1/inputs/binding.json";
const binding = JSON.parse(saved(bindingKey));
const fixture = JSON.parse(saved("BKL046-Drizzle-centering-reader-v1/fixture.json"));
const refById = new Map(fixture.arms.map(row=>[row.id,row]));
const packet = JSON.parse(fs.readFileSync(binding.arms[0].boundPacketPath));
const ratio = value => {
    const [n,d=1]=value.split("/");
    return Number(n)/Number(d);
};

function executeMock(scenario) {
    const room = path.join(out,scenario);

    const files = new Map();
    const local = leaf => {
        assert.match(leaf,/^[A-Za-z0-9_.-]+$/);
        assert.notEqual(leaf,"..");
        return path.join(room,leaf);
    };
    const io = {
        read:leaf=>{
            const full = path.isAbsolute(leaf)?leaf:local(leaf);
            return fs.readFileSync(full,leaf.endsWith(".json")?"utf8":null);
        },
        hash,size:value=>value.length,exists:leaf=>fs.existsSync(local(leaf)),
        writeOnce:(leaf,data)=>{
            const full=local(leaf);
            const fd=fs.openSync(full,"wx");
            try {
                fs.writeFileSync(fd,data);
                fs.fsyncSync(fd);
            } finally {
                fs.closeSync(fd);
            }
        }
    };
    const context=JSON.parse(fs.readFileSync(0,"utf8"));
    assert.equal(context.childPid,process.pid);
    assert.match(context.reservation,/^[0-9a-f-]{36}$/);
    assert.match(context.childCreationFiletime,/^[1-9][0-9]+$/);
    assert.equal(context.bindingSha256,pins[bindingKey]);
    assert.equal(context.descriptorSha256,JSON.parse(fs.readFileSync(path.join(__dirname,"protocollo.json"))).mockDescriptorSha256);
    fs.mkdirSync(room);
    const contextJson=JSON.stringify(context);
    const sameContext=ctx=>JSON.stringify(ctx)===contextJson;
    const layoutBytes=Buffer.from([0,0,128,63,0,0,0,128,0,0,0,62]);
    let executions=0;
    let closed=0;
    const owns = {
        verifyProcess:sameContext,
        findView:(ctx,id)=>({id,stableToken:files.get(id).token,handle:files.get(id).handle,contextJson}),
        sameView:(ctx,id,token)=>sameContext(ctx) && files.get(id)?.token===token,
        closeView:(ctx,id,token)=>{
            assert(owns.sameView(ctx,id,token));
            closed++;
            files.delete(id);
        }
    };
    const capture=sandbox.createCenteredDrizzleCapture(context,{io,ownership:owns,layout:{
        observe:()=>({contextJson,width:3,height:1,numberOfChannels:1,bitsPerSample:32,byteData:layoutBytes})
    }});
    io.writeOnce("layout.json",JSON.stringify({context,bytes:layoutBytes.toString("hex"),sha256:hash(layoutBytes)}));
    class Mock {
        constructor() {
            for (const key of Object.keys(packet))
                if (!key.endsWith("Symbol")) this[key]=null;
            this.kernelFunction=null;
            this.onError=null;
        }
        toSource() {return JSON.stringify(this.inputData);}
        executeGlobal() {
            executions++;
            const id=path.basename(this.inputData[0][1],".xdrz");
            const arm=refById.get(id);
            const readBit=scenario==="collapsed"?32:64;
            const key="file"+arm.fileBits+"/"+arm.mode+"/read"+readBit;
            const background=arm.mode==="centered"?1/65536:1/2;
            for (const role of ["integration","weight"]) {
                const view = role==="integration"?"sample":"weight";
                const data=Buffer.alloc(64*64*4);
                for (let j=0;j<64*64;j++)
                    data.writeFloatLE(role==="weight"?1:background,j*4);
                if (role==="integration")
                    for (const row of fixture.predictions)
                        data.writeFloatLE(ratio(row.arms[key][arm.label]),(row.y*64+row.x)*4);
                const token=String(executions)+"/"+view;
                files.set(view,{token,handle:{isNull:false,mainView:{fullId:view,image:{
                    width:64,height:64,numberOfChannels:1,bitsPerSample:32,isReal:true,
                    pixelData:()=>scenario==="bad-plane" && executions===2 && role==="weight"
                        ? data.subarray(4) : data}}}});
            }
            this.integrationImageId="sample";
            this.weightImageId="weight";
            return true;
        }
    }
    Mock.Kernel_Square=0;
    Mock.Abort=1;
    const runtime={build:1719,Process:Mock,stopRequested:()=>false,views:()=>[...files.keys()],
        closeOwned:capture.closeOwned,
        capture:(id,leaf)=>{
            const out=capture.capture(id,leaf);
            assert.equal(out.layoutSha256,hash(layoutBytes));
            io.writeOnce(leaf+".layout-link.json",JSON.stringify({context,view:id,leaf,
                 planeSha256:out.sha256,layoutSha256:out.layoutSha256}));
            return out;
        }
    };
    const result=sandbox.runCenteredDrizzleBatch(binding,context,{
        io,runtime,authority:{verify:sameContext},factory:sandbox.prepareCenteredDrizzleParameters
    });
    const expected=scenario==="bad-plane"?[2,1,2]:[8,8,16];
    assert.deepEqual([executions,result.completed,closed],expected);
    assert.equal(result.viewsRemaining,scenario==="bad-plane"?2:0);
    for (const name of fs.readdirSync(room))
        assert(fs.statSync(local(name)).isFile());
    return {executions,state:result.state,completed:result.completed,closed,physicalFiles:fs.readdirSync(room).length};
}

assert(["retained","bad-plane"].includes(scenarioArg));
const result=executeMock(scenarioArg);
process.exitCode=result.state==="OUTPUTS_RETAINED_FOR_POSTEXIT_AUDIT"?0:37;