"use strict";

const assert=require("node:assert/strict");
const {createHash}=require("node:crypto");
const {mkdtemp,readFile,writeFile,mkdir,rm}=require("node:fs/promises");
const os=require("node:os");
const path=require("node:path");
const {runInNewContext}=require("node:vm");
const {bindObserver}=require("./osservatore-nativo.cjs");
const hash=b=>createHash("sha256").update(b).digest("hex");

async function scenario(mode) {
   const folder=await mkdtemp(path.join(os.tmpdir(),"bkl046-v635-"));
   try {
      const native=mode.startsWith("native-");
      const fixture=native ? folder : path.join(folder,"pjsr-fixture");
      if(!native) await mkdir(fixture);
      const scope={operation:"1".repeat(32),reservation:"12345678-1234-1234-1234-123456789012",
         requestSha256:"2".repeat(64),pid:107};
      const child={pid:201,creationFiletime:"134406990473767102",imageSha256:"3".repeat(64),parentPid:107};
      const staged={"capture-entry.js":"4".repeat(64),"admission-binding.json":"5".repeat(64),"matrix.json":"6".repeat(64)};
      const finish=Buffer.from("finish");
      const marker=["DSG_BKL046_BN_TERMINAL_V1",scope.operation,scope.reservation,staged["capture-entry.js"],hash(finish)].join(" ");
      await writeFile(path.join(fixture,"capture-finish.json"),finish);
      if(!native || mode==="native-existing-console") await writeFile(path.join(fixture,"console.txt"),marker+"\n");
      const window={id:197648,app:"process:C:/Witness.exe"};
      let clicks=0, inspections=0, gone=false;
      const field=" 1 text field (Modifica) Terminale Value: "+marker+" ID: 131282\n";
      let echo="";
      if(mode==="native-focus-echo") echo="The focused UI element is "+field.trim()+".\n";
      if(mode==="native-unrelated-focus-echo") echo="The focused UI element is "+field.trim().replace("131282","999")+".\n";
      const tree=field+(mode==="ambiguous-terminal"?field:"")+" 7 button (Pulsante) Chiudi\n"+echo;
      const observer=await bindObserver({begin:{scope,child,staged,folder,captureMode:native?"native":"fixture",session:2},hwnd:"197648",
         inspectOriginal(ticket) {
            inspections++;
            const identity={context:ticket.context,hwnd:ticket.hwnd,app:window.app,session:2};
            if((mode==="changed-before-close"||mode==="native-changed-session")&&inspections===3) identity.session=3;
            return identity;
         },sky:{
            async list_windows(){return gone?[]:[window];},
            async get_window(){return window;},
            async get_window_state(){return {window,accessibility:{tree},
               screenshots:[{url:"data:image/jpeg;base64,/9j/2Q=="}]};},
            async click({window:target,element_index}){
               assert.deepEqual(target,window);
               assert.equal(element_index,7);
               clicks++;
               if(mode==="uncertain-click") throw Error("UNCERTAIN_CLICK");
               gone=mode!=="window-remains";
            }
         }});
      if(mode==="ambiguous-terminal"||mode==="native-unrelated-focus-echo") {
         await assert.rejects(observer.observe(),/TERMINAL_MARKER_MISSING_OR_AMBIGUOUS/);
         assert.equal(clicks,0);
         return {mode,clicks};
      }
      const observed=await observer.observe();
      const review={observationSha256:observed.observationSha256,engineIdle:true,imagesOpen:0,
         unsavedDocumentsOpen:0,activeDialogs:0};
      if(mode==="changed-finish") await writeFile(path.join(fixture,"capture-finish.json"),"altered");
      if(mode==="bad-review") review.observationSha256="0".repeat(64);
      if(mode==="native-diagnostic") await writeFile(path.join(folder,"capture-failure.json"),"failure");
      const expected={"changed-before-close":/WINDOW_IDENTITY_CHANGED_BEFORE_CLOSE/,
         "changed-finish":/FINISH_CHANGED_BEFORE_CLOSE/,"bad-review":/WINDOW_REVIEW_MISMATCH/,
         "uncertain-click":/UNCERTAIN_CLICK/,"native-existing-console":/EEXIST/,
         "native-diagnostic":/PJSR_FAILURE_DIAGNOSTIC_PRESENT/,"native-changed-session":/WRONG_INTERACTIVE_SESSION/}[mode];
      if(expected){
         await assert.rejects(observer.close(review),expected);
         await assert.rejects(observer.close(review),/action-pending/);
         await assert.rejects(observer.complete(),/action-pending/);
         assert.equal(clicks,mode==="uncertain-click"?1:0);
         return {mode,clicks};
      }
      const close=await observer.close(mode==="cross-realm" ? runInNewContext(JSON.stringify(review).replace(/^/,"(")+")") : review);
      const exitFiletime=(BigInt(Date.parse(close.sentUTC))*10000n+116444736000000000n+10000n).toString();
      await writeFile(path.join(folder,"window-exit.json"),JSON.stringify({pid:child.pid,exitFiletime,
         exitCode:mode==="nonzero-exit"?37:0}));
      if(mode==="window-remains"||mode==="nonzero-exit") {
         await assert.rejects(observer.complete(),mode==="window-remains" ?
            /ORIGINAL_WINDOW_STILL_PRESENT/ : /ORIGINAL_EXIT_UNCONFIRMED/);
         return {mode,clicks,completed:false};
      }
      assert.deepEqual(await observer.complete(),{windowAbsent:true,exitCode:0});
      await assert.rejects(observer.complete(),/completed/);
      const manifest=JSON.parse(await readFile(path.join(folder,"window-observed","manifest.json"),"utf8"));
      const after=JSON.parse(await readFile(path.join(folder,"window-observed","after.json"),"utf8"));
      assert.equal(manifest.reservation,scope.reservation);
      assert.equal(after.requestSha256,scope.requestSha256);
      assert.equal(clicks,1);
      if(native) assert.equal(await readFile(path.join(fixture,"console.txt"),"utf8"),marker+"\n");
      return {mode,clicks,completed:true};
   } finally {
      await rm(folder,{recursive:true});
   }
}
(async()=>{
   const cases=[];
   for(const mode of ["success","cross-realm","ambiguous-terminal","changed-before-close","changed-finish","bad-review",
                      "uncertain-click","window-remains","nonzero-exit","native-success","native-diagnostic",
                      "native-existing-console","native-changed-session","native-focus-echo","native-unrelated-focus-echo"]) cases.push(await scenario(mode));
   console.log(JSON.stringify({schema:"BKL046-BN-window-native-input-test-v636",cases,liveWindow:false},null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
