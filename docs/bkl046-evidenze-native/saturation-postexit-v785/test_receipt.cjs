"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {createExitSigner,readSignedExit}=require("./exit_receipt.cjs");
const [archivePath,gui,replica]=process.argv.slice(2);
const archive=fs.readFileSync(archivePath);
const sha=b=>crypto.createHash("sha256").update(b).digest("hex");
const key=crypto.generateKeyPairSync("ed25519");
const publicKey=key.publicKey.export({format:"der",type:"spki"}).toString("base64");
const requestId="10000000-1000-4000-9000-000000000001", reservation="20000000-2000-4000-9000-000000000001";
const identity={pid:12345,creationFiletime:"134398481352154997",sessionId:2,windowId:"0x4455"};
const context={operation:"BKL046_SATURATION_CAL9560_DSG_SHARED_001",requestId,reservation,
  subjectSha256:"a".repeat(64),admissionBindingSha256:"b".repeat(64),inputManifestSha256:"d".repeat(64),
  pixInsightSha256:"e".repeat(64),process:identity,startedUtc:"2026-12-01T10:00:00Z",
  storageBindingSha256:"f".repeat(64),inventorySha256:"c".repeat(64),activeSha256:"1".repeat(64),originalSha256:"2".repeat(64)};
const sealBytes=Buffer.from(JSON.stringify({schema:"BKL046_SATURATION_NUMERICAL_SEAL_V1",bindingSha256:context.storageBindingSha256,
  manifestSha256:context.inventorySha256,cases:32,checks:160,apertureRefusals:2}));
context.sealSha256=sha(sealBytes);
const make=(value=context)=>createExitSigner({context:value,privateKey:key.privateKey,expectedPublic:publicKey,
  contextBytes:Buffer.from(JSON.stringify(value))});
const consoleBytes=Buffer.from("CAL9560\nDSG_BKL046_CAL9560_TERMINAL_V1 "+
  [requestId,reservation,context.subjectSha256,context.admissionBindingSha256,context.inventorySha256].join(" ")+"\n");
const frameBytes=Buffer.from("synthetic capture");
const observed={...identity,requestId,reservation,captureSha256:sha(frameBytes),consoleSha256:sha(consoleBytes)};
const exit={...identity,requestId,reservation,captureSha256:observed.captureSha256,sealSha256:context.sealSha256,
  sameHandle:true,normalClose:true,code:0,closedUtc:"2026-12-01T10:00:02Z",exitedUtc:"2026-12-01T10:00:03Z"};
const registry={activeSha256:context.activeSha256,originalSha256:context.originalSha256,
  originalParentStillOwned:true,reservationStillHeld:true};
const args={exit,registry,archive,sealedUtc:"2026-12-01T10:00:01Z",observedUtc:"2026-12-01T10:00:04Z",failurePresent:false};
const good=make();
const observations={consoleBytes,frameBytes,sealBytes,observed};
good.confirmTerminal(observations);
const packet=good.issue(args);
const value=readSignedExit(packet,publicKey,Buffer.from(JSON.stringify(context)));
assert.equal(JSON.parse(value.bytes).archiveSha256,sha(archive));
assert.throws(()=>good.issue(args),/ORDER/);
assert.throws(()=>make().confirmTerminal({...observations,consoleBytes:Buffer.concat([consoleBytes,consoleBytes]),
  observed:{...observed,consoleSha256:sha(Buffer.concat([consoleBytes,consoleBytes]))}}),/EXACT_CONSOLE_MARKER/);
function negative(options,reason){
  const signer=make();signer.confirmTerminal(observations);assert.throws(()=>signer.issue(options),reason);
}
negative({...args,exit:{...exit,sameHandle:false}},/OWNED_EXIT/);
negative({...args,registry:{...registry,activeSha256:"0".repeat(64)}},/REGISTRY/);
negative({...args,sealedUtc:"2026-12-01T10:00:05Z"},/TIME_ORDER/);
const oldSeal=fs.readFileSync(path.join(replica,"numerical-seal.json"));
const oldBinding=JSON.parse(fs.readFileSync(path.join(replica,"binding.json")));
const seen=JSON.parse(fs.readFileSync(path.join(gui,"exit.json")));
assert.notEqual(seen.pid,oldBinding.pid);
const impossible={...context,requestId:oldBinding.requestId,reservation:oldBinding.reservation,
  process:{...seen,pid:oldBinding.pid,creationFiletime:oldBinding.creationFiletime},sealSha256:sha(oldSeal)};
assert.throws(()=>make(impossible).confirmTerminal({consoleBytes:fs.readFileSync(path.join(gui,"console.txt")),
  frameBytes:fs.readFileSync(path.join(gui,"frame.bmp")),sealBytes:oldSeal,
  observed:{...seen,consoleSha256:sha(fs.readFileSync(path.join(gui,"console.txt")))}}),/TERMINAL_OBSERVATION/);
console.log(JSON.stringify({syntheticSignedReceipt:true,mixedRealReplicasRefused:true,duplicateMarkerRefused:true,
  wrongHandleRefused:true,changedRegistryRefused:true,badTimelineRefused:true,releaseAuthorized:false}));