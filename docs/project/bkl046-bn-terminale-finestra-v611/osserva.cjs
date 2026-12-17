"use strict";

const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const sha = bytes => createHash("sha256").update(bytes).digest("hex");
const PREFIX = "DSG_BKL046_BN_TERMINAL_V1 ";
const IMAGE = "C:/Program Files/PixInsight/bin/PixInsight.exe";
const IMAGE_PIN = "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943";
const PINS = {
   "bkl051-sky-state-review.cjs":"b7615aee24b7d348ea89e9a2fd49362fc416095b102c232a6ed95fefd547064c",
   "bkl051-sky-observer.cjs":"524858ccd9b48055867fba387f6af2098eca7ad2bdcd16dd7511a2d6fd0f33ad",
   "bkl051-windows-window-identity.cjs":"d5f9b599e71cb765d56095e58f1e0a8833c595fd9d41cbad8aa59e420da1f3e3"
};
const markers = text => text.split(/\r?\n/).map(line => line.trim()).filter(line => line.startsWith(PREFIX));
const fields = ["operation","reservation","pid","creationFiletime","imageSha256","sourceSha256",
   "bindingSha256","finishSha256"];

function pinned(directory, name) {
   const file = path.resolve(directory,name);
   const raw = fs.readFileSync(file);
   assert.equal(sha(raw),PINS[name],"WINDOW_COMPONENT_PIN_CHANGED");
   // The three pinned routines only import built-ins.
   const exported = {exports:{}};
   new Function("require","module",raw.toString("utf8"))(specifier => {
      assert(specifier.startsWith("node:"));
      return require(specifier);
   },exported);
   return exported.exports;
}

function expectedTerminal(scope) {
   for (const key of ["imageSha256","sourceSha256","bindingSha256","finishSha256"])
      assert.match(scope[key],/^[a-f0-9]{64}$/);
   assert.equal(scope.imageSha256,IMAGE_PIN);
   assert.match(scope.operation,/^[a-f0-9]{32}$/);
   assert.match(scope.reservation,/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/);
   assert(Number.isSafeInteger(scope.pid) && scope.pid > 0 && scope.pid < 2**32);
   assert.match(scope.creationFiletime,/^[1-9][0-9]{16,18}$/);
   return PREFIX+[scope.operation,scope.reservation,scope.sourceSha256,scope.finishSha256].join(" ");
}

function makeTerminalObserver({directory,sky,reviewActualFrame,fixtureInspector}) {
   const {makeStateReader} = pinned(directory,"bkl051-sky-state-review.cjs");
   const {createObserver} = pinned(directory,"bkl051-sky-observer.cjs");
   const {inspectWindow} = pinned(directory,"bkl051-windows-window-identity.cjs");
   const read = makeStateReader(reviewActualFrame);
   const inspect = fixtureInspector ?? inspectWindow;
   return async function observeTerminal(scope, hwnd) {
      const expected = expectedTerminal(scope);
      assert.match(hwnd,/^[1-9][0-9]{0,19}$/);
      const context = Object.freeze(Object.fromEntries(fields.map(key=>[key,scope[key]])));
      let live;
      let a11y;
      const ticket = Object.freeze({context,hwnd,expires:Date.now()+120000});
      function inspectIdentity() {
         const created = BigInt(context.creationFiletime).toString(16).padStart(16,"0");
         const result = inspect({...ticket,context:{...context,creationFiletime:created}},IMAGE);
         assert.deepEqual(result.context,{...context,creationFiletime:created},"WINDOW_PROCESS_CHANGED");
         assert.equal(result.hwnd,hwnd,"WINDOW_HANDLE_CHANGED");
         assert(Number.isInteger(result.session) && result.session>0);
         return {...result,context};
      }
      const observer = createObserver({sky,inspectOriginal() {
         live=inspectIdentity();
         return live;
      },async readProbeState(state) {
         const snapshot = await read(state);
         a11y = state.accessibility;
         return snapshot;
      }});
      const result = await observer.observe(ticket);
      assert.deepEqual(inspectIdentity(),live,"WINDOW_CHANGED_DURING_OBSERVATION");
      assert.deepEqual(markers(result.payloads.console.toString("utf8")),[expected],"TERMINAL_MARKER_MISMATCH");
      const sources = [a11y.document_text,a11y.selected_text,a11y.tree].filter(value=>typeof value==="string");
      const represented = sources.map(markers).filter(lines=>lines.length>0);
      assert(represented.length>0,"TERMINAL_NOT_IN_ACCESSIBILITY");
      for (const lines of represented)
         assert.deepEqual(lines,[expected],"TERMINAL_ACCESSIBILITY_AMBIGUOUS");
      assert.equal(sha(result.payloads.frame),result.reviewed.binding.frameSha256);
      assert.equal(Date.now()<ticket.expires,true,"TERMINAL_OBSERVATION_EXPIRED");
      const evidence = Object.fromEntries(Object.entries(result.payloads).map(([name,value])=>[name,sha(value)]));
      return {manifest:{schema:"BKL046-BN-terminal-window-v611",origin:fixtureInspector ? "fixture" : "windows-observer",
         ...context,hwnd,session:live.session,observedUTC:result.observation.observedUTC,evidence},
         payloads:result.payloads};
   };
}
module.exports={makeTerminalObserver,expectedTerminal};
