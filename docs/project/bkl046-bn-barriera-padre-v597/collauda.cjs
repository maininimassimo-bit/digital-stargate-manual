"use strict";

const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const {EventEmitter} = require("node:events");
const {PassThrough,Writable} = require("node:stream");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {startCapture} = require("./barriera.cjs");
const PIN = "2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2";
const LIFE = "134398481352154997";
const TOKEN = "11111111-2222-4333-8444-555555555555";
const OP = "1".repeat(32);
const sha = (data) => createHash("sha256").update(data).digest("hex");
const bytes = fs.readFileSync(process.argv[2]);
assert.equal(sha(bytes), PIN);
const tick = () => new Promise(resolve => setImmediate(resolve));

function simulatedChild(pid,stdin) {
   const stdout = new PassThrough();
   const stderr = new PassThrough();
   return Object.assign(new EventEmitter(), {pid,stdin,stdout,stderr,exitCode:null,signalCode:null,
      stdio:[stdin,stdout,stderr,new PassThrough()]});
}

async function scenario(mode) {
   const traces = [];
   const request = {operation:OP};
   const requestBytes = Buffer.from(JSON.stringify(request));
   let scope;
   let releaseCommands = 0;
   const reply = (v) => guard.stdout.write(JSON.stringify(v)+"\n");
   const guard = simulatedChild(917,new Writable({write(data,_encoding,done) {
      const row = JSON.parse(data.toString());
      if (row.command === "BIND_ORIGINAL") {
         assert.equal(row.creationFiletime, LIFE);
         traces.push("guardian-bind");
         setImmediate(() => reply({status:"ORIGINAL_BOUND",pid:918,callerPid:process.pid,
            creationFiletime:mode==="bad-bind" ? "100000000000000000" : LIFE}));
      } else {
         assert.equal(row.command,"RELEASE");
         releaseCommands++;
         traces.push("release");
         setImmediate(() => reply({status:"LEASE_RELEASED"}));
      }
      done();
   }}));
   const instantiate = vm.runInThisContext("(function(module,require){" + bytes.toString("utf8") + "\n})");
   const exported = {exports:{}};
   instantiate(exported, name => {
      if (name === "node:path")
         return path;
      assert.equal(name,"node:child_process");
      return {spawn(_exe,args) {
         assert(args.includes("--guardian"));
         assert(args.includes(OP));
         traces.push("guardian-start");
         return guard;
      }};
   });

   let parent;
   const work = startCapture({
      request,requestBytes,python:"C:\\fictional\\python.exe",
      async authenticateRequest(raw,data,pin) {
         assert.equal(pin,sha(raw));
         assert.equal(data.operation,OP);
         traces.push("request-auth");
         if (mode==="unauthorized")
            throw Error("REQUEST_DENIED");
      },
      startOriginal:exported.exports.startOriginal,
      startParent() {
         traces.push("parent-start");
         parent = simulatedChild(918,new Writable({write(data,_encoding,done) {
            scope = JSON.parse(data.toString());
            assert.equal(scope.requestSha256,sha(requestBytes));
            traces.push("parent-barrier");
            done();
         }}));
         parent.stdin.on("finish",() => {
            if (!scope)
               return;
            setImmediate(() => {
               parent.exitCode = mode==="parent-failure" ? 9 : 0;
               traces.push("parent-exit");
               parent.emit("close",parent.exitCode,null);
            });
         });
         setImmediate(() => parent.stdio[3].end(Buffer.from("918 "+LIFE+"\n")));
         return parent;
      },
      async readBoundRecords(identity) {
         assert.equal(identity.creationFiletime,LIFE);
         traces.push("bound-record-read");
         return {
            active:Buffer.from(JSON.stringify({protocol:"DSG_PI_SERIAL_V1",milestone:"BKL-046",
               operation:mode==="bad-active" ? "2".repeat(32) : OP,reservation:TOKEN})),
            original:Buffer.from('{"pid":918,"callerPid":'+process.pid+',"creationFiletime":'+LIFE+'}')
         };
      },
      async collectPostExit(expected) {
         traces.push("artifact-custody");
         assert.equal(expected.reservation,TOKEN);
         assert.equal(expected.creationFiletime,LIFE);
         assert.equal(parent.exitCode,0);
         return {operation:expected.operation,reservation:expected.reservation,parentPid:918,
            parentCreationFiletime:LIFE,requestSha256:expected.requestSha256,archiveSha256:"b".repeat(64),
            completedCaseRecords:mode==="partial-capture" ? 3 : 24};
      }
   });

   const error = {
      unauthorized:/REQUEST_DENIED/,denied:/LEASE_NOT_READY/,"bad-bind":/ORIGINAL_BIND_MISMATCH/,
      "bad-active":/WRONG_BOUND_RECORDS/,"parent-failure":/PARENT_NOT_SUCCESSFULLY_EXITED/,
      "partial-capture":/POSTEXIT_CUSTODY_MISMATCH/
   }[mode];
   const outcome = error ? assert.rejects(work,error) : work;
   await tick();
   if (mode!=="unauthorized") {
      traces.push("guardian-reply");
      reply({status:mode==="denied" ? "LEASE_DENIED" : "LEASE_READY",reservation:TOKEN});
   }
   const result = await outcome;
   if (!error) {
      assert(result.released);
      assert.equal(releaseCommands,1);
      assert.deepEqual(traces,["request-auth","guardian-start","guardian-reply","parent-start",
         "guardian-bind","bound-record-read","parent-barrier","parent-exit","artifact-custody","release"]);
   } else {
      assert.equal(releaseCommands,0);
      if (["unauthorized","denied"].includes(mode))
         assert(!parent);
      if (["bad-bind","bad-active"].includes(mode))
         assert(!scope);
      if (mode==="parent-failure")
         assert(!traces.includes("artifact-custody"));
   }
   return {mode,traces,releaseCommands};
}

(async () => {
   const results = [];
   for (const mode of ["success","unauthorized","denied","bad-bind","bad-active","parent-failure","partial-capture"])
      results.push(await scenario(mode));
   console.log(JSON.stringify({installedAdapterSha256:PIN,results,exactAdapterExecutedWithMocks:true,
      realProcessSpawns:0,realRegistryAccessesDuringReplay:0,admissionRequested:false,nativeCalls:0},null,2));
})().catch(err => {console.error(err.stack);process.exitCode=1;});
