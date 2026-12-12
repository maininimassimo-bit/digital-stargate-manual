"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const [root, scenario] = process.argv.slice(2);
const leaf = name => path.join(root,name);
const read = file => fs.readFileSync(file);
const plan = JSON.parse(read(leaf("plan.json")));
const frames = JSON.parse(read(leaf("frames.json")));
const expectedErrors = {
    absentTicket: "WITNESS_TICKET_TIMEOUT",
    ticketAtDeadline: "WITNESS_TICKET_TIMEOUT",
    registryChangedWhileWaiting: "WITNESS_WAIT_REGISTRY",
    wrongTicketMode: "WITNESS_TICKET_SCOPE",
    oldReservation: "WITNESS_ACTIVATION_TICKET",
    alteredEntry: "WITNESS_STAGE_PIN",
    changedOriginals: "WITNESS_WAIT_REGISTRY",
    otherFiletimeWithPinnedBytes: "WITNESS_WAIT_REGISTRY",
    alteredAsset: "WITNESS_ASSET_PIN",
    gateChangedDuringIntegration: "WITNESS_R4_RECORD_PIN",
    gateChangedWhileShowing: "WITNESS_R4_RECORD_PIN"
};
const ticket = leaf("ticket.json");
const live = leaf("state/active.json");
const receipt = plan.output;
const bind = JSON.parse(read(ticket));
const original = leaf("state/"+bind.binding.reservation+"-original.json");
const digest = value => crypto.createHash("sha256").update(value).digest("hex");
const windows = new Map();
let calls = 0;

function mutateJson(file, modify) {
    const obj = JSON.parse(read(file));
    modify(obj);
    fs.writeFileSync(file, JSON.stringify(obj));
}

class Rect {
    constructor(x,y,w,h) { this.bounds = [x,y,w,h]; }
}
class Hash {
    static SHA256 = 256;
    constructor(mode) { assert.equal(mode,Hash.SHA256); }
    hash(bytes) { return {toHex() { return digest(bytes); }}; }
}
function window(id, frame, field, size) {
    const grid = new Float32Array(size*size);
    let at = 0;
    for (const y of frame.y)
        for (const x of frame.x) grid[y*size+x] = frame[field][at++];
    windows.set(id, {
        mainView:{image:{
            width:size,height:size,numberOfChannels:1,
            getSamples(target,rect,channel) {
                assert.deepEqual(rect.bounds,[0,0,size,size]);
                assert.equal(channel,0);
                assert.equal(target.length,grid.length);
                target.set(grid);
            }
        }},
        forceClose() { windows.delete(id); }
    });
}
class DrizzleIntegration {
    static Kernel_Square = 1;
    static Abort = 1;
    executeGlobal() {
        const slot = calls++;
        const op = plan.operations[slot];
        assert.deepEqual(JSON.parse(JSON.stringify(this.inputData)),op.inputs.map(file=>[true,file,""]));
        assert.equal(this.scale,op.scale);
        assert.equal(this.enableRejection,op.rejection);
        assert.equal(this.dropShrink,.7);
        this.integrationImageId = "int";
        this.weightImageId = "weight";
        window("int",frames[slot],"values",33*op.scale);
        window("weight",frames[slot],"weights",33*op.scale);
        if (scenario==="gateChangedDuringIntegration" && slot===7) fs.appendFileSync(live," ");
        return true;
    }
}
const restore = new Map();
let virtualMs=0;
const markers=[];
let flushes=0, shows=0;
const ticketBefore=read(ticket);
function edit(file, method) {
    restore.set(file,read(file));
    method();
}
if (["absentTicket","ticketDelayed","ticketAtDeadline","registryChangedWhileWaiting"].includes(scenario))
    edit(ticket,()=>fs.unlinkSync(ticket));
if (scenario==="registryChangedWhileWaiting") edit(live,()=>{});
if (scenario==="wrongTicketMode") edit(ticket,()=>mutateJson(ticket,obj=>obj.mode="NATIVE_CAPTURE"));
if (scenario==="oldReservation") edit(ticket,()=>mutateJson(ticket,obj=>obj.binding.reservation="fe07f35f-ab77-430a-87b7-a529f2187768"));
if (scenario==="alteredEntry") edit(leaf("entry.js"),()=>fs.appendFileSync(leaf("entry.js")," "));
if (scenario==="alteredAsset") {
    const file = Object.keys(plan.assets)[0];
    edit(file,()=>fs.appendFileSync(file," "));
}
if (scenario==="changedOriginals") edit(original,()=>fs.appendFileSync(original," "));
if (scenario==="otherFiletimeWithPinnedBytes") {
    edit(original,()=>fs.writeFileSync(original,read(original).toString().replace("134407791390663561","134407791390663562")));
    edit(ticket,()=>mutateJson(ticket,obj=>obj.originalSha256=digest(read(original))));
}
if (["gateChangedDuringIntegration","gateChangedWhileShowing"].includes(scenario)) edit(live,()=>{});
const sandbox = {
    DSGN11BWitnessReplica: true,
    CryptographicHash: Hash,
    console:{
        writeln(line){markers.push(line);},
        flush(){flushes++;},
        show(){
            shows++;
            if(scenario==="gateChangedWhileShowing")fs.appendFileSync(live," ");
        }
    },
    ElapsedTime:class {constructor(){this.start=virtualMs;}get value(){return (virtualMs-this.start)/1000;}},
    System:{msleep(ms){
        assert.equal(ms,100);
        virtualMs+=ms;
        if((scenario==="ticketDelayed"&&virtualMs===400)||(scenario==="ticketAtDeadline"&&virtualMs===15000))
            fs.writeFileSync(ticket,ticketBefore,{flag:"wx"});
        if(scenario==="registryChangedWhileWaiting"&&virtualMs===100)fs.appendFileSync(live," ");
    }},
    CoreApplication: {versionBuild:1719,processEvents(){}}, 
    Rect,DrizzleIntegration,
    ImageWindow:{get windows(){return Array.from(windows.values());},windowById(id){return windows.get(id);}},
    File:{
        exists:fs.existsSync,
        readFile:read,
        readTextFile:file=>read(file).toString("utf8"),
        writeTextFile(file,data){assert.equal(file,receipt);fs.writeFileSync(file,data,{flag:"wx"});}
    }
};
const run = () => { const raw=read(leaf("entry.js")).toString("ascii"); assert.ok(raw.startsWith("#engine v8\n")); return vm.runInNewContext(raw.slice(11),sandbox,{timeout:10000}); };
try {
    if (Object.hasOwn(expectedErrors,scenario)) {
        assert.throws(run,new RegExp(expectedErrors[scenario]));
        assert.equal(fs.existsSync(receipt),false);
        assert.equal(calls,scenario==="gateChangedDuringIntegration"?8:0);
        assert.equal(markers.filter(x=>x.startsWith("DSG_N11B_DONE ")).length,0);
        assert.equal(shows,["gateChangedDuringIntegration","gateChangedWhileShowing"].includes(scenario)?1:0);
    } else {
        run();
        assert.equal(calls,8);
        const marker="DSG_N11B_DONE "+bind.binding.reservation+" "+digest(read(leaf("entry.js")))+" "+digest(read(receipt));
        assert.deepEqual(markers,["DSG_N11B_WAIT "+bind.binding.reservation+" "+digest(read(leaf("entry.js"))),marker]);
        assert.equal(flushes,2);
        assert.equal(shows,1);
    }
    assert.equal(windows.size,0);
} finally {
    for (const [file,bytes] of restore) fs.writeFileSync(file,bytes);
}
console.log(JSON.stringify({scenario,calls}));