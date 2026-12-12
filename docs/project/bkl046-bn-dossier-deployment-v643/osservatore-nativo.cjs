"use strict";

const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const {mkdir,readFile,writeFile,rename} = require("node:fs/promises");
const path = require("node:path");

const identityKeys = ["pid","creationFiletime","imageSha256"];
const requestKeys = ["operation","reservation","requestSha256"];
const digest = value => createHash("sha256").update(value).digest("hex");
const subset = (value,keys) => Object.fromEntries(keys.map(key=>[key,value[key]]));
const utc = () => new Date().toISOString();
const frameFile = "frame.jpg";
const terminalPrefix = "DSG_BKL046_BN_TERMINAL_V1 ";

async function bindObserver({sky,inspectOriginal,begin,hwnd,closeLabel="Chiudi"}) {
   const {scope,child,staged,folder,captureMode="fixture",session} = structuredClone(begin);
   assert(["native","fixture"].includes(captureMode),"CAPTURE_MODE_INVALID");
   if (captureMode==="native") assert(Number.isInteger(session)&&session>0,"INTERACTIVE_SESSION_REQUIRED");
   assert.match(scope.operation,/^[a-f0-9]{32}$/);
   assert.match(scope.reservation,/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/);
   for (const hash of [scope.requestSha256,child.imageSha256,...Object.values(staged)])
      assert.match(hash,/^[a-f0-9]{64}$/);
   assert.equal(child.parentPid,scope.pid);
   assert(Number.isSafeInteger(child.pid)&&child.pid>0);
   assert.match(child.creationFiletime,/^[1-9][0-9]{16,18}$/);
   assert.match(hwnd,/^[1-9][0-9]{0,19}$/);
   const request = Object.freeze({...subset(scope,requestKeys),...subset(child,identityKeys),hwnd});
   const expectedTicket = {context:{...request,creationFiletime:BigInt(child.creationFiletime).toString(16).padStart(16,"0")},hwnd};
   const raw = captureMode==="native" ? folder : path.join(folder,"pjsr-fixture");
   const destination = path.join(folder,"window-observed");
   const file = (name,data) => writeFile(path.join(destination,name),data,{flag:"wx"});
   const read = name => readFile(path.join(raw,name));
   async function ensureNoDiagnostic() {
      if(captureMode!=="native") return;
      try { await read("capture-failure.json"); throw Error("PJSR_FAILURE_DIAGNOSTIC_PRESENT"); }
      catch(error) { if(error.code!=="ENOENT") throw error; }
   }
   await ensureNoDiagnostic();
   const initialFinish = await read("capture-finish.json");
   const finishSha256 = digest(initialFinish);
   const sourceSha256 = staged["capture-entry.js"];
   const bindingSha256 = staged["admission-binding.json"];
   const marker = terminalPrefix+[scope.operation,scope.reservation,sourceSha256,finishSha256].join(" ");
   const idle = {engineIdle:true,imagesOpen:0,unsavedDocumentsOpen:0,activeDialogs:0};
   let phase = "ready";
   let original, observed, receipt, accepted, beforeBytes;

   async function currentIdentity() {
      const actual = await inspectOriginal(structuredClone(expectedTicket));
      assert.deepEqual(actual.context,expectedTicket.context,"WINDOW_PROCESS_CHANGED");
      assert.equal(actual.hwnd,hwnd,"WINDOW_HANDLE_CHANGED");
      assert(Number.isInteger(actual.session)&&actual.session>0);
      if (captureMode==="native") assert.equal(actual.session,session,"WRONG_INTERACTIVE_SESSION");
      assert.equal(typeof actual.app,"string");
      return actual;
   }
   function matchWindow(window) {
      return String(window.id)===hwnd && window.app.toLowerCase()===original.app.toLowerCase();
   }
   async function observe() {
      assert.equal(phase,"ready");
      phase="observing";
      original=await currentIdentity();
      const windows=(await sky.list_windows()).filter(matchWindow);
      assert.equal(windows.length,1,"ORIGINAL_WINDOW_AMBIGUOUS_OR_MISSING");
      const target=await sky.get_window({id:windows[0].id,app:windows[0].app});
      const state=await sky.get_window_state({window:target,include_screenshot:true,include_text:true});
      assert(matchWindow(state.window),"CAPTURED_DIFFERENT_WINDOW");
      assert.deepEqual(await currentIdentity(),original,"WINDOW_IDENTITY_CHANGED_DURING_CAPTURE");
      const tree=state.accessibility.tree;
      const lines=tree.split(/\r?\n/);
      const markerLines=lines.filter(line=>/^\s*\d+ text field .*? Value: /.test(line)&&
         line.split(" Value: ").at(-1).replace(/ ID: \d+$/,"")===marker);
      assert.equal(markerLines.length,1,"TERMINAL_MARKER_MISSING_OR_AMBIGUOUS");
      const focusEcho="The focused UI element is "+markerLines[0].trim()+".";
      assert.equal(lines.filter(line=>line.includes(terminalPrefix)&&line.trim()!==focusEcho).length,1,"TERMINAL_MARKER_MISSING_OR_AMBIGUOUS");
      const control=lines.map(line=>line.match(/^\s*(\d+) button(?: \(.*?\))? (.+)$/))
         .filter(match=>match?.[2]===closeLabel);
      assert.equal(control.length,1,"NORMAL_CLOSE_CONTROL_AMBIGUOUS_OR_MISSING");
      assert.equal(state.screenshots.length,1,"WINDOW_CAPTURE_REQUIRED");
      const shot=state.screenshots[0].url;
      assert(shot.startsWith("data:image/jpeg;base64,")&&shot.length<=24<<20,"WINDOW_FRAME_FORMAT");
      const frame=Buffer.from(shot.slice(shot.indexOf(",")+1),"base64");
      assert(frame.length>=4&&frame[0]===0xff&&frame[1]===0xd8,"JPEG_FRAME_REQUIRED");
      const console=captureMode==="native" ? Buffer.from(marker+"\n") : await read("console.txt");
      assert.deepEqual(console.toString("utf8").split(/\r?\n/).filter(Boolean),[marker],"TERMINAL_FILE_MISMATCH");
      const hashes={frameSha256:digest(frame),treeSha256:digest(tree),consoleSha256:digest(console)};
      beforeBytes={frame,tree,console};
      observed={window:structuredClone(state.window),index:Number(control[0][1]),stamp:utc(),
         hashes,observationSha256:digest(JSON.stringify({request,hashes,session:original.session}))};
      phase="observed";
      return {hwnd,session:original.session,marker,observationSha256:observed.observationSha256,
         frameSha256:hashes.frameSha256,treeSha256:hashes.treeSha256};
   }
   async function close(review) {
      assert.equal(phase,"observed");
      phase="action-pending";
      const approval={observationSha256:observed.observationSha256,...idle};
      assert.deepEqual(Object.keys(review).sort(),Object.keys(approval).sort(),"WINDOW_REVIEW_MISMATCH");
      assert.deepEqual(subset(review,Object.keys(approval)),approval,"WINDOW_REVIEW_MISMATCH");
      assert(Date.now()-Date.parse(observed.stamp)<25000,"WINDOW_OBSERVATION_EXPIRED");
      await ensureNoDiagnostic();
      assert.equal(digest(await read("capture-finish.json")),finishSha256,"FINISH_CHANGED_BEFORE_CLOSE");
      assert.deepEqual(await currentIdentity(),original,"WINDOW_IDENTITY_CHANGED_BEFORE_CLOSE");
      assert(Date.now()-Date.parse(observed.stamp)<25000,"WINDOW_OBSERVATION_EXPIRED");
      await mkdir(destination);
      if (captureMode==="native")
         await writeFile(path.join(raw,"console.txt"),beforeBytes.console,{flag:"wx",flush:true});
      const manifest={...request,schema:"BKL046-BN-preclose-v1",origin:"windows-observer",
         parentPid:scope.pid,session:original.session,observedUTC:observed.stamp,sourceSha256,
         bindingSha256,finishSha256,hashes:observed.hashes,review:idle};
      await Promise.all([file(frameFile,beforeBytes.frame),file("tree.txt",beforeBytes.tree),
         file("console.txt",beforeBytes.console),file("manifest.json",JSON.stringify(manifest))]);
      assert(Date.now()-Date.parse(observed.stamp)<25000,"WINDOW_OBSERVATION_EXPIRED");
      receipt={...request,action:"sky.click",elementIndex:observed.index,
         frameSha256:observed.hashes.frameSha256,treeSha256:observed.hashes.treeSha256,sentUTC:utc()};
      await sky.click({window:observed.window,element_index:observed.index});
      await file("action.json",JSON.stringify(receipt));
      accepted=(await sky.list_windows()).filter(matchWindow);
      phase="action-sent";
      return {sentUTC:receipt.sentUTC,immediateAbsence:accepted.length===0};
   }
   async function complete() {
      assert.equal(phase,"action-sent");
      const ended=JSON.parse(await readFile(path.join(folder,"window-exit.json"),"utf8"));
      assert(ended.pid===child.pid&&ended.exitCode===0&&/^[1-9][0-9]{16,18}$/.test(ended.exitFiletime),
         "ORIGINAL_EXIT_UNCONFIRMED");
      assert(BigInt(ended.exitFiletime)>=BigInt(Date.parse(receipt.sentUTC))*10000n+116444736000000000n,
         "ORIGINAL_EXIT_BEFORE_ACTION");
      assert.equal((await sky.list_windows()).filter(matchWindow).length,0,"ORIGINAL_WINDOW_STILL_PRESENT");
      phase="completed";
      const after={...request,windowAbsent:true,observedUTC:utc()};
      const pending=path.join(folder,"after-pending.json");
      await writeFile(pending,JSON.stringify(after),{flag:"wx"});
      await rename(pending,path.join(destination,"after.json"));
      return {windowAbsent:true,exitCode:ended.exitCode};
   }
   return {observe,close,complete};
}

module.exports={bindObserver};
