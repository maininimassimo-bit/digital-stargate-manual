"use strict";

const assert = require("node:assert/strict");
const {spawn} = require("node:child_process");
const {createHash,randomUUID} = require("node:crypto");
const {once} = require("node:events");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const [python, adapter, coordinator, barrier, observer, scratch] = process.argv.slice(2);
const worker = process.argv[8];
const adapterPin = process.argv[9];
const barrierPin = process.argv[10];
const sha = value => createHash("sha256").update(value).digest("hex");
function readPinned(name, expected) {
   const bytes = fs.readFileSync(name);
   assert.equal(sha(bytes),expected);
   return bytes.toString("utf8");
}

const adapterText = readPinned(adapter,adapterPin);
readPinned(barrier,barrierPin);
const {startCapture} = require(barrier);
const instantiate = vm.runInThisContext("(function(module,require){" + adapterText + "\n})");

async function scenario(mode) {
   const operation = randomUUID().replaceAll("-","");
   const state = fs.mkdtempSync(path.join(scratch,mode+"-"));
   const request = {operation};
   const requestBytes = Buffer.from(JSON.stringify(request));
   let guardian, guardianClosed, parent;
   let output = "";
   let sealedWitness;
   const exported = {exports:{}};
   instantiate(exported, name => {
      if (name === "node:path")
         return path;
      assert.equal(name,"node:child_process");
      return {spawn(exe,args,options) {
         assert(!guardian);
         assert.equal(exe,python);
         assert.deepEqual(args,["-I","-S","-B",
            "K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py",
            "--milestone","BKL-046","--operation",operation,"--guardian","--identity-v2"]);
         guardian = spawn(exe,["-I","-S","-B",worker,"guard",coordinator,state,operation],options);
         guardianClosed = once(guardian,"close");
         guardianClosed.catch(()=>{});
         return guardian;
      }};
   });

   let reservation;
   const work = startCapture({
      request,requestBytes,python,startOriginal:exported.exports.startOriginal,
      async authenticateRequest(raw,data,pin) {
         assert.equal(data.operation,operation);
         assert.equal(sha(raw),pin);
      },
      startParent() {
         parent = spawn(python,["-I","-S","-B",worker,"parent",observer,operation,mode],
            {windowsHide:true,stdio:["pipe","pipe","pipe","pipe"]});
         parent.stdout.setEncoding("utf8");
         parent.stdout.on("data",chunk => {output += chunk;});
         parent.stderr.on("data",chunk => process.stderr.write(chunk));
         return parent;
      },
      async readBoundRecords(identity) {
         const active = fs.readFileSync(path.join(state,"active.json"));
         reservation = JSON.parse(active).reservation;
         assert.equal(sha(active),sha(fs.readFileSync(path.join(state,reservation+"-acquired.json"))));
         const original = fs.readFileSync(path.join(state,reservation+"-original.json"));
         assert.equal(identity.callerPid,process.pid);
         if (mode==="bound-read-failure")
            throw Error("BOUND_READ_FAILED");
         return {active,original};
      },
      async collectPostExit(scope) {
         const record = JSON.parse(output);
         const {protocol, ...receivedScope} = record.scope;
         assert.equal(protocol,"BKL046_BN_PARENT_BARRIER_V1");
         assert.deepEqual(receivedScope,scope);
         assert.equal(record.witness.exitCode,0);
         assert.notEqual(record.witness.pid,scope.pid);
         assert(BigInt(record.witness.creationFiletime) >= BigInt(scope.creationFiletime));
         assert(BigInt(record.witness.exitFiletime) > BigInt(record.witness.creationFiletime));
         sealedWitness = record.witness;
         return {operation:scope.operation,reservation:scope.reservation,parentPid:scope.pid,
            parentCreationFiletime:scope.creationFiletime,requestSha256:scope.requestSha256,
            completedCaseRecords:mode==="partial" ? 1 : 24,archiveSha256:sha(Buffer.from(output))};
      }
   });

   if (mode==="success")
      assert.equal((await work).released,true);
   else
      await assert.rejects(work,{
         partial:/POSTEXIT_CUSTODY_MISMATCH/,
         "parent-failure":/PARENT_NOT_SUCCESSFULLY_EXITED/,
         "bound-read-failure":/BOUND_READ_FAILED/
      }[mode]);
   // Check exit after the launcher's own cleanup, with no rescue EOF by this harness.
   assert.notEqual(guardian.exitCode,null);
   assert.deepEqual(await guardianClosed,[mode==="success" ? 0 : 1,null]);
   if (parent.exitCode === null)
      await once(parent,"close");
   const retained = fs.existsSync(path.join(state,"active.json"));
   const released = fs.existsSync(path.join(state,reservation+"-released.json"));
   assert.notEqual(retained,released);
   assert.equal(released,mode==="success");
   if (released)
      assert.equal(JSON.parse(fs.readFileSync(path.join(state,reservation+"-released.json"))).parentExitCode,0);
   if (mode==="bound-read-failure") {
      assert.equal(output,"");
      assert.equal(parent.exitCode,2);
   }
   return {mode,operation,reservation,retained,released,guardianExitCode:guardian.exitCode,
      parentExitCode:parent.exitCode,
      custodyCallbackValidatedWitness:Boolean(sealedWitness),witness:sealedWitness ?? null};
}

(async () => {
   const cases = [];
   for (const mode of ["success","parent-failure","partial","bound-read-failure"])
      cases.push(await scenario(mode));
   console.log(JSON.stringify({schema:"BKL046-BN-node-r4-scratch-v601",cases,
      realNodeAndPython:true,adapterSha256:adapterPin,barrierSha256:barrierPin,harnessForcedGuardianEof:false,installedCoordinatorSourceUnmodified:true,
      fixtureCountSuppliedByHarness:true,productionRegistryAccessed:false,productionAdmissionRequested:false,
      pixInsightStarted:false,scientificClosures:0},null,2));
})().catch(error => {console.error(error);process.exitCode=1;});
