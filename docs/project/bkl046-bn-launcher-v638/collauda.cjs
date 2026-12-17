"use strict";

const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {createHash}=require("node:crypto");
const {spawnSync}=require("node:child_process");
const {audit,startReviewed}=require("./launcher.cjs");
const state="K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json";
const output="//172.30.246.1/DSG-H-Codex$/coordinatore-r4-bkl046/BKL046-BN-native";
const sha=file=>createHash("sha256").update(fs.readFileSync(file)).digest("hex");

(async()=>{
   const before=sha(state);
   const report=audit();
   assert.equal(report.outputRootExists,true);
   assert.equal(report.canRequestAdmission,false);
   assert(report.reasons.includes("R4_RESERVATION_RETAINED"));
   assert(report.reasons.includes("BN_REVIEW_AND_LIVE_OBSERVER_AUTHORITY_UNAVAILABLE"));
   await assert.rejects(startReviewed(Buffer.from(JSON.stringify({operation:"1".repeat(32)}))),
      /R4_RESERVATION_RETAINED.*BN_REVIEW_AND_LIVE_OBSERVER_AUTHORITY_UNAVAILABLE/);
   const cli=spawnSync(process.execPath,[path.join(__dirname,"launcher.cjs"),"run"],{encoding:"utf8"});
   assert.equal(cli.status,2);
   assert.match(cli.stderr,/only the read-only audit/);
   assert.equal(sha(state),before);
   assert.deepEqual(fs.readdirSync(output),[]);
   const pi=spawnSync("C:/Windows/System32/tasklist.exe",["/FI","IMAGENAME eq PixInsight.exe","/NH"],{encoding:"utf8"});
   assert.equal(pi.status,0);
   assert(!pi.stdout.includes("PixInsight.exe"));
   console.log(JSON.stringify({schema:"BKL046-BN-launcher-preflight-v638",...report,
      canonicalActiveSha256BeforeAfter:before,runCliRefused:true,reviewedInvocationRefused:true,
      noNativeAttemptDirectory:true},null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
