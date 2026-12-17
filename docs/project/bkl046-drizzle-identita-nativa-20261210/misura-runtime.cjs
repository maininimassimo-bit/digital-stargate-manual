"use strict";
const assert=require("node:assert/strict"), fs=require("node:fs");
const {verifyRuntime}=require(process.argv[2]);
const subject=JSON.parse(fs.readFileSync(process.argv[3]));
const policy={python:subject.python,node:subject.node,pythonSha256:subject.runtimePins[subject.python],
              nodeSha256:subject.runtimePins[subject.node],providerSha256:subject.providerSha256};
verifyRuntime(policy,subject);
assert.throws(()=>verifyRuntime({...policy,python:subject.node},subject),/Python differs from subject/);
assert.throws(()=>verifyRuntime({...policy,nodeSha256:"0".repeat(64)},subject),/Node pin differs from subject/);
assert.throws(()=>verifyRuntime({...policy,providerSha256:"0".repeat(64)},subject),/provider member pin differs/);
