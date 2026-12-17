"use strict";

const assert = require("node:assert/strict");
const {spawn,execFileSync} = require("node:child_process");
const {createHash,randomUUID} = require("node:crypto");
const {once} = require("node:events");
const fs = require("node:fs");
const {PassThrough} = require("node:stream");
const path = require("node:path");
const vm = require("node:vm");

const [python, adapter, coordinator, barrier, observer, scratch] = process.argv.slice(2);
const worker = process.argv[8];
const adapterPin = process.argv[9];
const barrierPin = process.argv[10];
const [archiver,reader,dossier,archiveRoot,stageRoot,normalizer,generator] = process.argv.slice(11);
const sha = value => createHash("sha256").update(value).digest("hex");
function readPinned(name, expected) {
   const bytes = fs.readFileSync(name);
   assert.equal(sha(bytes),expected);
   return bytes.toString("utf8");
}

const adapterText = readPinned(adapter,adapterPin);
readPinned(barrier,barrierPin);
readPinned(worker,"71e25689b5118d7a9b666da7bc573b617794a8a9897b8ab9b1c0403cd433f830");

const {startCapture} = require(barrier);
const instantiate = vm.runInThisContext("(function(module,require){" + adapterText + "\n})");

function fixtureWindow(archiveRoot,evidence,raw,scope,child,staged,mode) {
   const frame=fs.readFileSync(path.join(archiveRoot,"BKL046-BN-chiusura-interattiva-v619","preclose-frame.jpg"));
   assert.equal(sha(frame),"03f72fd79a96f6a4f6b82c687ff432eadc18db024991e08b5c2b11c7f1eba371");
   const console=fs.readFileSync(path.join(raw,"console.txt"));
   const tree=Buffer.from("Value: "+console.toString("utf8"));
   const all={...Object.fromEntries(["operation","reservation","requestSha256"].map(key=>[key,scope[key]])),
      ...Object.fromEntries(["pid","creationFiletime","imageSha256"].map(key=>[key,child[key]])),
      hwnd:"38666314"};
   const birth=BigInt(child.creationFiletime), exit=BigInt(child.exitFiletime);
   function utc(ticks) {
      return new Date(Number(ticks/10000n)-11644473600000).toISOString();
   }
   const during=(birth+exit)/2n;
   const hashes={frameSha256:sha(frame),treeSha256:sha(tree),consoleSha256:sha(console)};
   const manifest={...all,schema:"BKL046-BN-preclose-v1",origin:"fixture",parentPid:scope.pid,
      session:2,observedUTC:utc((birth+9999n)/10000n*10000n),
      sourceSha256:staged["capture-entry.js"], bindingSha256:staged["admission-binding.json"],
      finishSha256:sha(fs.readFileSync(path.join(raw,"capture-finish.json"))),hashes,
      review:{engineIdle:true,imagesOpen:0,unsavedDocumentsOpen:0,activeDialogs:mode==="busy-window"?1:0}};
   const action={...all,action:"sky.click",sentUTC:utc(during),frameSha256:hashes.frameSha256,
      treeSha256:hashes.treeSha256};
   const after={...all,windowAbsent:true,observedUTC:mode==="early-disappearance"?utc(during):utc(exit+10000n)};
   if (mode==="wrong-window") action.hwnd="38666315";
   if (mode==="wrong-reservation") action.reservation="00000000-0000-0000-0000-000000000000";
   fs.mkdirSync(evidence);
   for(const [name,value] of Object.entries({"manifest.json":manifest,"action.json":action,"after.json":after}))
      fs.writeFileSync(path.join(evidence,name),JSON.stringify(value),{flag:"wx"});
   for(const [name,value] of Object.entries({"frame.jpg":frame,"tree.txt":tree,"console.txt":console}))
      fs.writeFileSync(path.join(evidence,name),value,{flag:"wx"});
}

async function scenario(mode) {
   const operation = randomUUID().replaceAll("-","");
   const state = fs.mkdtempSync(path.join(scratch,mode+"-"));
   const request = {operation};
   const requestBytes = Buffer.from(JSON.stringify(request));
   let guardian, guardianClosed, parent;
   let output = "", parentErrors = "";
   let sealedWitness;
   let releaseCommands = 0;
   let droppedReleaseReplies = 0;
   let launcherReportedRelease = false;
   let capturedReadback;
   let staged, verifiedXisfCount = 0;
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
         const send = guardian.stdin.write.bind(guardian.stdin);
         guardian.stdin.write = (data,...args) => {
            if (JSON.parse(data.toString()).command==="RELEASE")
               releaseCommands++;
            return send(data,...args);
         };
         if (mode==="lost-release-reply") {
            const realStdout = guardian.stdout;
            const delivered = new PassThrough();
            let pending = "";
            realStdout.setEncoding("utf8");
            realStdout.on("data",chunk => {
               pending += chunk;
               let end;
               while ((end=pending.indexOf("\n"))!==-1) {
                  const frame = pending.slice(0,end+1);
                  pending = pending.slice(end+1);
                  if (JSON.parse(frame).status==="LEASE_RELEASED")
                     droppedReleaseReplies++;
                  else
                     delivered.write(frame);
               }
            });
            realStdout.on("error",error => delivered.destroy(error));
            realStdout.on("end",() => delivered.end(pending));
            guardian.stdout = delivered;
         }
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
         parent = spawn(python,["-I","-S","-B",worker,"parent",observer,operation,mode,
            state,archiveRoot,stageRoot,sha(requestBytes)],{windowsHide:true,stdio:["pipe","pipe","pipe","pipe"]});
         if (mode==="altered-frame") {
            const end = parent.stdin.end.bind(parent.stdin);
            parent.stdin.end = (bytes,callback) => {
               if (!Buffer.isBuffer(bytes))
                  return end(bytes,callback);
               const altered=JSON.parse(bytes);
               altered.requestSha256="f".repeat(64);
               return end(Buffer.from(JSON.stringify(altered)+"\n"),callback);
            };
         }
         parent.stdout.setEncoding("utf8");
         parent.stdout.on("data",chunk => {output += chunk;});
         parent.stderr.on("data",chunk => {parentErrors += chunk;});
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
      async finalizeR4(scope) {
         assert.notEqual(guardian.exitCode,null);
         const raw = execFileSync(python,["-I","-S","-B",archiver,"fixture",reader,dossier,state],
            {input:JSON.stringify(scope),windowsHide:true,timeout:10000,maxBuffer:16384});
         capturedReadback = JSON.parse(raw);
         assert.deepEqual(capturedReadback,JSON.parse(fs.readFileSync(
            path.join(dossier,scope.operation+"-"+scope.reservation,"readback.json"))));
         return capturedReadback;
      },
      async collectPostExit(scope) {
         const record = JSON.parse(output);
         const {protocol, ...receivedScope} = record.scope;
         assert.equal(protocol,"BKL046_BN_PARENT_BARRIER_V1");
         assert.deepEqual(receivedScope,scope);
         assert.equal(record.nativeCommandVerified,true);
         assert.equal(record.witness.parentPid,scope.pid);
         assert.equal(record.witness.imageSha256,sha(fs.readFileSync(python)));
         assert.equal(record.witness.exitCode,0);
         assert.notEqual(record.witness.pid,scope.pid);
         assert(BigInt(record.witness.creationFiletime) >= BigInt(scope.creationFiletime));
         assert(BigInt(record.witness.exitFiletime) > BigInt(record.witness.creationFiletime));
         sealedWitness = record.witness;
         assert.equal(record.observedExclusiveGuard,true);
         const target=path.join(stageRoot,scope.operation+"-"+scope.reservation);
         assert.deepEqual(Object.keys(record.staged).sort(),["admission-binding.json","capture-entry.js","matrix.json"]);
         for (const [file,pin] of Object.entries(record.staged))
            assert.equal(sha(fs.readFileSync(path.join(target,file))),pin);
         staged=record.staged;
         const raw = path.join(target,"pjsr-fixture");
         const verified = path.join(target,"verified-fixture");
         execFileSync(process.execPath,[generator,
            path.join(archiveRoot,"BKL046-BN-cattura-candidata-v594","cattura.js"),
            path.join(target,"matrix.json"),
            path.join(archiveRoot,"BKL046-BN-cattura-candidata-v594","collauda.cjs"),
            path.join(target,"capture-entry.js"),path.join(target,"admission-binding.json"),
            raw,path.join(archiveRoot,"BKL046-BN-XISF-v606","fixtures")],
            {windowsHide:true,timeout:10000,maxBuffer:16384});
         const evidence=path.join(target,"window-fixture");
         fixtureWindow(archiveRoot,evidence,raw,scope,record.witness,record.staged,mode);
         const check=()=>execFileSync(python,["-I","-S","-B",normalizer,archiveRoot,raw,verified,evidence],
            {input:JSON.stringify({scope,child:record.witness,staged:record.staged}),
             windowsHide:true,timeout:30000,maxBuffer:65536,stdio:["pipe","pipe","pipe"]});
         let result;
         try {
            result=JSON.parse(check());
         } catch (error) {
            const expected = {
               "wrong-window": "CLOSE_WINDOW_SCOPE_MISMATCH",
               "wrong-reservation": "WINDOW_REQUEST_OR_PROCESS_MISMATCH",
               "busy-window": "WINDOW_IDLE_UNCONFIRMED",
               "early-disappearance": "WINDOW_AFTER_OBSERVATION_BEFORE_EXIT"
            }[mode];
            if (expected && error.stderr?.toString().includes(expected))
               throw Error(expected,{cause:error});
            throw error;
         }
         assert.equal(result.kind,"fixture");
         assert.deepEqual([result.operation,result.reservation,result.requestSha256],
                          [scope.operation,scope.reservation,scope.requestSha256]);
         assert.deepEqual(result.pixinsight,{pid:record.witness.pid,creationFiletime:record.witness.creationFiletime});
         assert.equal(result.completedCaseRecords,24);
         assert.equal(result.nativeAdmissionVerified,false);
         assert.equal(result.verifiedXisfCount,result.completedCaseRecords);
         verifiedXisfCount=result.verifiedXisfCount;
         assert.equal(result.window.origin,"fixture");
         assert.deepEqual([result.window.operation,result.window.reservation,result.window.pid],
                          [scope.operation,scope.reservation,record.witness.pid]);
         assert.equal(result.archiveSha256,sha(fs.readFileSync(verified+"-custody.json")));
         return {...result,parentPid:result.originalParent.pid,parentCreationFiletime:result.originalParent.creationFiletime};
      }
   });

   if (mode==="success")
      assert.equal(launcherReportedRelease=(await work).released,true);
   else
      await assert.rejects(work,error => {
         const expected = {
            partial:/POSTEXIT_CUSTODY_MISMATCH/,
            "parent-failure":/PARENT_NOT_SUCCESSFULLY_EXITED/,
            "bound-read-failure":/BOUND_READ_FAILED/,
            "lost-release-reply":/GUARDIAN_EXIT 0 null/,
            "altered-frame":/PARENT_NOT_SUCCESSFULLY_EXITED/,

            "wrong-window":/CLOSE_WINDOW_SCOPE_MISMATCH/,
            "wrong-reservation":/WINDOW_REQUEST_OR_PROCESS_MISMATCH/,
            "busy-window":/WINDOW_IDLE_UNCONFIRMED/,
            "early-disappearance":/WINDOW_AFTER_OBSERVATION_BEFORE_EXIT/
         }[mode];
         assert.match(error.message,expected);
         assert.equal(error.r4Readback,capturedReadback);
         if (mode!=="bound-read-failure")
            assert(capturedReadback);
         return true;
      });
   // Check exit after the launcher's own cleanup, with no rescue EOF by this harness.
   assert.notEqual(guardian.exitCode,null);
   const completedRelease = mode==="success" || mode==="lost-release-reply";
   assert.deepEqual(await guardianClosed,[completedRelease ? 0 : 1,null]);
   assert.equal(releaseCommands,completedRelease ? 1 : 0);
   assert.equal(droppedReleaseReplies,mode==="lost-release-reply" ? 1 : 0);
   if (parent.exitCode === null)
      await once(parent,"close");
   const retained = fs.existsSync(path.join(state,"active.json"));
   const released = fs.existsSync(path.join(state,reservation+"-released.json"));
   assert.notEqual(retained,released);
   assert.equal(released,completedRelease);
   let releaseRecordSha256 = null;
   if (released) {
      const acquired = JSON.parse(fs.readFileSync(path.join(state,reservation+"-acquired.json")));
      const raw = fs.readFileSync(path.join(state,reservation+"-released.json"));
      const {parentExitCode,releasedUTC,...repeated} = JSON.parse(raw);
      assert.deepEqual(repeated,acquired);
      assert.equal(parentExitCode,0);
      assert(Number.isFinite(Date.parse(releasedUTC)) && Date.parse(releasedUTC)>=Date.parse(acquired.startedUTC));
      releaseRecordSha256 = sha(raw);
   }
   if (capturedReadback) {
      assert.equal(capturedReadback.status,released ? "RELEASE_CONFIRMED" : "RETAINED");
      assert.equal(capturedReadback.sha256.released ?? null,releaseRecordSha256);
   }
   if (mode==="altered-frame")
      assert.equal(fs.existsSync(path.join(stageRoot,operation+"-"+reservation)),false);
   if (mode==="bound-read-failure") {
      assert.equal(output,"");
      assert.equal(parent.exitCode,2);
   }
   if (mode==="parent-failure") assert.match(parentErrors,/OWNED_CHILD_EXIT_CODE:37/);
   if (mode==="altered-frame") assert.match(parentErrors,/REVIEWED_REQUEST_MISMATCH/);
   if (mode==="success") assert.equal(parentErrors,"");
   return {mode,operation,reservation,retained,released,releaseCommands,droppedReleaseReplies,
      launcherReportedRelease,releaseRecordSha256,observedChildExitCode:mode==="parent-failure" ? 37 : sealedWitness?.exitCode ?? null,readback:capturedReadback ?? null,guardianExitCode:guardian.exitCode,
      parentExitCode:parent.exitCode,verifiedXisfCount,staged:staged ?? null,
      custodyCallbackValidatedWitness:Boolean(sealedWitness),witness:sealedWitness ?? null};
}

(async () => {
   const cases = [];
   for (const mode of ["success","wrong-window","wrong-reservation","busy-window","early-disappearance","lost-release-reply"])
      cases.push(await scenario(mode));
   console.log(JSON.stringify({schema:"BKL046-BN-window-custody-v633",cases,
      realNodeAndPython:true,adapterSha256:adapterPin,barrierSha256:barrierPin,harnessForcedGuardianEof:false,installedCoordinatorSourceUnmodified:true,
      fixtureCountSuppliedByHarness:false,syntheticXisfInputs:true,liveWindowObservedInThisRun:false,productionRegistryAccessed:false,productionAdmissionRequested:false,
      pixInsightStarted:false,scientificClosures:0},null,2));
})().catch(error => {console.error(error);process.exitCode=1;});
