"use strict";

const assert=require("node:assert/strict");
const fs=require("node:fs");
const {createHash}=require("node:crypto");
const {observedTerminal}=require("./terminale.cjs");
const [treeFile,markerFile]=process.argv.slice(2);
const tree=fs.readFileSync(treeFile,"utf8");
const marker=fs.readFileSync(markerFile,"utf8").trim();
assert.deepEqual(observedTerminal({tree},marker),{line:marker,sources:["tree"]});
assert.deepEqual(observedTerminal({tree,document_text:marker},marker),{line:marker,sources:["document","tree"]});
const row=tree.split("\n").find(line=>line.includes(marker));
for (const state of [
   {tree:tree+"\n"+row},
   {tree:tree.replace("Value: "+marker,"Label: "+marker)},
   {tree:tree.replace(marker,marker.replace(/a{32}/,"b".repeat(32)))},
   {tree,selected_text:"prefix "+marker},
   {tree:"No terminal observed"},
])
   assert.throws(()=>observedTerminal(state,marker));
console.log(JSON.stringify({actualAccessibilityReplay:true,negativeCases:5,
   terminalSha256:createHash("sha256").update(marker).digest("hex")},null,2));
