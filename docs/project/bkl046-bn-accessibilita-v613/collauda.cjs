"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {makeTerminalObserver,expectedTerminal}=require("./osserva.cjs");
const [directory,fixture,witness]=process.argv.slice(2);
const sha=data=>crypto.createHash("sha256").update(data).digest("hex");
const bytes=(folder,name)=>fs.readFileSync(path.join(folder,name));
const binding=bytes(fixture,"admission-binding.json");
const {operation,reservation}=JSON.parse(binding);
const identity=JSON.parse(bytes(witness,"identita.json"));
const observed=JSON.parse(bytes(witness,"osservazione.json"));
const scope={operation,reservation,pid:identity.pid,creationFiletime:identity.creationFiletime,
   imageSha256:"76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943",
   sourceSha256:sha(bytes(fixture,"capture-entry.js")),bindingSha256:sha(binding),
   finishSha256:sha(bytes(fixture,"capture-finish.json"))};
const tree=bytes(witness,"accessibilita.txt");
const frame=bytes(witness,"finestra.jpg");
const term=expectedTerminal(scope);
assert.equal(sha(tree),observed.treeSha256);
assert.equal(sha(frame),observed.frameSha256);
assert.equal(sha(term),observed.markerSha256);

async function replay(mode) {
   const window={id:Number(identity.hwnd),app:"process:replay",title:"Test witness"};
   const rawText=tree.toString("utf8");
   const accessibility={document_text:null,selected_text:null,tree:rawText};
   let inspectionCount=0;
   let reviewed=0;
   const sky={
      async list_windows(){return [window];},
      async get_window(){return window;},
      async get_window_state(){
         if (mode==="duplicate")
            accessibility.tree+="\n"+rawText.split("\n").find(line=>line.includes(term));
         if (mode==="different-control")
            accessibility.tree=rawText.replace("Value: "+term,"Label: "+term);
         return {window,accessibility,screenshots:[{url:"data:image/jpeg;base64,"+frame.toString("base64")}]};
      }
   };
   const observer=makeTerminalObserver({directory,parser:path.join(witness,"terminale.cjs"),sky,
      fixtureInspector(ticket){
         inspectionCount++;
         return {context:mode==="identity-changed"&&inspectionCount===2 ?
            {...ticket.context,pid:ticket.context.pid+1}:ticket.context,hwnd:identity.hwnd,
            app:window.app,session:identity.session};
      },
      async reviewActualFrame({state,binding}){
         reviewed++;
         assert.equal(sha(state.accessibility.tree),observed.treeSha256);
         assert.equal(binding.frameSha256,observed.frameSha256);
         if(mode==="observation-mutated")
            accessibility.tree+=" ";
         return {binding,engineIdle:true,imagesOpen:0,unsavedDocumentsOpen:0,
            activeDialogs:mode==="active-dialog" ? 1 : 0,
            visibleConsole:mode==="wrong-review-text" ? term+" changed" : term};
      }});
   if(mode==="success"){
      const result=await observer(scope,identity.hwnd);
      assert.equal(inspectionCount,2);
      assert.equal(reviewed,1);
      assert.deepEqual(result.manifest.terminalSources,["tree"]);
      assert.equal(result.manifest.evidence.console,observed.markerSha256);
      assert.equal(result.manifest.evidence.frame,observed.frameSha256);
      assert.equal(JSON.parse(result.payloads.tool).accessibility.tree,rawText);
      return {mode,inspectionCount,reviewed,evidence:result.manifest.evidence};
   }
   const expected={
      duplicate:/TERMINAL_SOURCE_AMBIGUOUS_OR_CHANGED/,"different-control":/UNRECOGNIZED_TERMINAL_REPRESENTATION/,
      "identity-changed":/WINDOW_PROCESS_CHANGED/,"wrong-review-text":/REVIEWED_DIFFERENT_TERMINAL/,
      "observation-mutated":/UI_STATE_MUTATED_DURING_REVIEW/,"active-dialog":/UI_STATE_UNRESOLVED/
   };
   await assert.rejects(observer(scope,identity.hwnd),expected[mode]);
   return {mode,rejected:true,inspectionCount,reviewed};
}
(async()=>{
   const cases=[];
   for (const mode of ["success","duplicate","different-control","identity-changed","wrong-review-text",
      "observation-mutated","active-dialog"])
      cases.push(await replay(mode));
   console.log(JSON.stringify({schema:"BKL046-BN-UI-accessibility-bridge-v613",cases,
      sourceFrameAndTreeFromActualWitness:true,liveProviderInThisReplay:false,pixInsightStarted:false},null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
