"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {makeTerminalObserver,expectedTerminal}=require("./osserva.cjs");
const [directory,fixture]=process.argv.slice(2);
const sha=data=>crypto.createHash("sha256").update(data).digest("hex");
const binding=fs.readFileSync(path.join(fixture,"admission-binding.json"));
const {operation,reservation}=JSON.parse(binding);
const scope={operation,reservation,pid:124,creationFiletime:"134406942957140000",
   imageSha256:"76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943",
   sourceSha256:sha(fs.readFileSync(path.join(fixture,"capture-entry.js"))),bindingSha256:sha(binding),
   finishSha256:sha(fs.readFileSync(path.join(fixture,"capture-finish.json")))};
const term=expectedTerminal(scope);
assert.equal(fs.readFileSync(path.join(fixture,"console.txt"),"utf8").trim(),term);

async function replay(mode) {
   const chosen={id:9508,app:"process:fixture",title:"Test witness"};
   const frame=Buffer.from("fixture frame");
   let checked=0;
   const sky={
      async list_windows(){return mode==="ambiguous-window" ? [chosen,chosen] : [chosen];},
      async get_window(){return chosen;},
      async get_window_state(){
         return {window:chosen,screenshots:[{url:"data:image/png;base64,"+frame.toString("base64")}],
            accessibility:{document_text:mode==="duplicate-marker" ? term+"\n"+term : term,
               selected_text:term}};
      }
   };
   const observer=makeTerminalObserver({directory,sky,
      fixtureInspector(ticket) {
         checked++;
         return {context:mode==="identity-changed" && checked===2 ?
            {...ticket.context,pid:ticket.context.pid+1}:ticket.context,hwnd:String(chosen.id),
            app:chosen.app,session:1};
      },
      async reviewActualFrame({binding}){
         return {binding:mode==="frame-changed" ? {...binding,frameSha256:"0".repeat(64)} : binding,
            engineIdle:true,imagesOpen:0,unsavedDocumentsOpen:0,activeDialogs:0,
            visibleConsole:mode==="missing-marker" ? "unobserved text" : term};
      }});
   const expected={"duplicate-marker":/TERMINAL_ACCESSIBILITY_AMBIGUOUS/,
      "identity-changed":/WINDOW_PROCESS_CHANGED/,"frame-changed":/REVIEWED_DIFFERENT_UI_STATE/,
      "missing-marker":/CONSOLE_TEXT_NOT_IN_OBSERVED_ACCESSIBILITY/};
   if(mode==="success"){
      const result=await observer(scope,String(chosen.id));
      assert.equal(result.manifest.origin,"fixture");
      assert.equal(result.manifest.evidence.console,sha(term));
      assert.equal(result.manifest.evidence.frame,sha(frame));
      assert.equal(result.manifest.hwnd,String(chosen.id));
      assert.equal(checked,2);
      return {mode,inspections:checked,evidence:result.manifest.evidence};
   }
   await assert.rejects(observer(scope,String(chosen.id)),expected[mode]);
   return {mode,rejected:true,inspections:checked};
}
(async()=>{
   const cases=[];
   for (const mode of ["success","duplicate-marker","identity-changed","frame-changed","missing-marker","ambiguous-window"])
      cases.push(await replay(mode));
   console.log(JSON.stringify({schema:"BKL046-BN-terminal-window-test-v611",cases,
      windowProviderSimulated:true,nativeAdmissionRequested:false,pixInsightStarted:false},null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
