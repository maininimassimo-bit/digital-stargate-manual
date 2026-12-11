"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {createHash}=require("node:crypto");
const hash=bytes=>createHash("sha256").update(bytes).digest("hex");
const {pins}=JSON.parse(fs.readFileSync(path.join(__dirname,"protocollo.json")));
function pinned(key){
    const row=pins[key], absolute=path.resolve(__dirname,row.path), raw=fs.readFileSync(absolute);
    assert.equal(hash(raw),row.sha256);
    return {raw,absolute};
}
const {createObserver}=require(pinned("skyObserver").absolute);
const {makeStateReader}=require(pinned("stateReader").absolute);
const {createTerminalObserver}=require(pinned("adapter").absolute);
const receipt=pinned("receipt").raw;
const consoleText=pinned("transcript").raw.toString("ascii").trimEnd();
const data=JSON.parse(receipt);
const report={};
async function test(name){
    const started=Date.now()-1000;
    const ticket={context:{reservation:data.reservation,descriptorSha256:data.descriptorSha256,
        bindingSha256:data.bindingSha256,pid:data.childPid,creationFiletime:data.childCreationFiletime},
        hwnd:"101",started,expires:Date.now()+20000};
    const app="fixture.exe", frame=Buffer.from("fixture frame");
    const id=name==="wrong-window"?102:101;
    const visible=name==="duplicate-marker"?consoleText+"\n"+consoleText:consoleText;
    const window={app,id,title:"fixture"};
    const sky={
        async list_windows(){return [{app,id:101,title:"fixture"}];},
        async get_window(){return window;},
        async get_window_state(){return {window,
            accessibility:{document_text:name==="missing-accessibility"?"unrelated":visible},
            screenshots:[{url:"data:image/png;base64,"+frame.toString("base64")}]};},
    };
    let identityReads=0;
    async function inspectOriginal(){
        identityReads++;
        return {context:ticket.context,app,
            hwnd:name==="identity-changed"&&identityReads>=3?"102":ticket.hwnd};
    }
    const readProbeState=makeStateReader(async ({binding})=>({binding,
        engineIdle:name!=="busy",imagesOpen:0,activeDialogs:0,unsavedDocumentsOpen:0,visibleConsole:visible}));
    const skyObserver=createObserver({sky,inspectOriginal,readProbeState});
    const observe=async item=>{
        const sample=await skyObserver.observe(item);
        if(name==="frame-replaced") sample.payloads.frame=Buffer.from("foreign frame");
        if(name==="stale") sample.observation.observedUTC=new Date(started-1).toISOString();
        return sample;
    };
    const readReceipt=async ()=>name==="changed-receipt"?Buffer.concat([receipt,Buffer.from(" ")]):receipt;
    const run=createTerminalObserver({observe,inspectOriginal,readReceipt});
    if(name==="success"){
        const result=await run(ticket);
        assert.equal(result.receiptSha256,hash(receipt));
        assert.equal(result.consoleSha256,hash(Buffer.from(consoleText)));
        assert.equal(result.frameSha256,hash(frame));
        assert.equal(identityReads,3);
        return "accepted";
    }
    await assert.rejects(run(ticket));
    return "refused";
}
(async ()=>{
    for(const name of ["success","duplicate-marker","wrong-window","missing-accessibility","busy",
        "identity-changed","frame-replaced","stale","changed-receipt"])
        report[name]=await test(name);
    // Ensure the frozen PJSR publisher emits before flushing.
    const calls=[];
    const vm=require("node:vm");
    const realm=vm.createContext({File:{exists:()=>false,writeTextFile:(_,raw)=>calls.push(["file",raw]),
        readFile:()=>Buffer.from(calls[0][1])},ByteArray:{stringToUTF8:v=>Buffer.from(v)},
        console:{writeln:v=>calls.push(["marker",v]),flush:()=>calls.push(["flush"])},
        runDrizzlePipeLayoutSmoke:()=>data});
    vm.runInContext(pinned("publisher").raw.toString("utf8"),realm);
    realm.publishDrizzleLayoutReceipt({helper:{handoff:"O:/fixture/handoff.json"},context:{}},
        {verifyPrerequisites:()=>true,verifyProcess:()=>true,hash});
    assert.deepEqual(calls.map(row=>row[0]),["file","marker","flush"]);
    assert.equal(calls[1][1],consoleText);
    console.log(JSON.stringify({schema:"BKL046_DRIZZLE_ORIGINAL_CONSOLE_TEST_V1",scenarios:report,
        pinnedSkyObserver:true,skyAndPjsrSimulated:true,consoleFlush:true,nativeExecutions:0,
        scientificClosures:0,admissionRequested:false}));
})().catch(error=>{console.error(error);process.exitCode=1;});
