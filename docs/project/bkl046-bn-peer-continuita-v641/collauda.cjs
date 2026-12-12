"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs/promises");
const path=require("node:path");
const {assignment,bindPeer,bindVerifier}=require("./continuita.cjs");
const enc=o=>Buffer.from(JSON.stringify(o));
const [folder,reportPath]=process.argv.slice(2);
const names=["manifest.json","action.json","after.json","frame.jpg","tree.txt","console.txt"];

async function scenario(mode,fixture) {
   const {ready,boot,r4,child,bytes,now}=fixture;
   const operator=crypto.generateKeyPairSync("ed25519");
   const peer=crypto.generateKeyPairSync("ed25519");
   const otherPeer=crypto.generateKeyPairSync("ed25519");
   const verifier=bindVerifier({ready,boot,peerPublic:peer.publicKey,operatorPublic:operator.publicKey});
   const producer=bindPeer({ready,boot,peerPrivate:peer.privateKey,operatorPublic:operator.publicKey});
   const args={r4,child,issuedUtc:new Date(now-30000).toISOString(),
      expiresUtc:new Date(now+30000).toISOString(),operatorPrivate:operator.privateKey};
   const assignmentRaw=assignment({enrollment:verifier.enrollment,...args});
   const attest=()=>producer.attest({assignmentRaw,r4,child,readEvidence:async()=>bytes,now:()=>now});
   let attestationRaw=await attest();
   const v={attestationRaw,assignmentRaw,r4,child,bytes,now};
   if(mode==="other-peer"){
      const alien=bindPeer({ready,boot,peerPrivate:otherPeer.privateKey,operatorPublic:operator.publicKey});
      const alienVerifier=bindVerifier({ready,boot,peerPublic:otherPeer.publicKey,operatorPublic:operator.publicKey});
      const alienAssignment=assignment({enrollment:alienVerifier.enrollment,...args});
      v.attestationRaw=await alien.attest({assignmentRaw:alienAssignment,r4,child,readEvidence:async()=>bytes,now:()=>now});
   }
   if(mode==="other-assignment"){
      v.assignmentRaw=assignment({enrollment:verifier.enrollment,...args,issuedUtc:new Date(now-31000).toISOString()});
   }
   if(mode==="wrong-reservation")v.r4={...r4,reservation:"00000000-0000-0000-0000-000000000000"};
   if(mode==="wrong-child")v.child={...child,pid:child.pid+1};
   if(mode==="wrong-original")v.r4={...r4,originalSha256:"0".repeat(64)};
   if(mode==="after-timeout")v.now=now+31000;
   if(mode==="frame-altered")v.bytes={...bytes,"frame.jpg":Buffer.concat([bytes["frame.jpg"],Buffer.from([1])])};
   if(mode==="closure-altered"){
      const action=JSON.parse(bytes["action.json"]);
      action.sentUTC=new Date(Date.parse(action.sentUTC)+1).toISOString();
      v.bytes={...bytes,"action.json":enc(action)};
   }
   if(mode==="extra-evidence")v.bytes={...bytes,"extra.log":Buffer.from("added")};
   let guard=verifier;
   if(mode==="wrong-challenge"){
      guard=bindVerifier({ready:{...ready,challengeSha256:"0".repeat(64)},boot,
         peerPublic:peer.publicKey,operatorPublic:operator.publicKey});
   }
   const invoke=()=>guard.verify({...v,now:()=>v.now});
   const errors={"other-peer":/SIGNATURE_INVALID/,"other-assignment":/ATTESTATION_SCOPE/,
      "wrong-original":/ASSIGNMENT_SCOPE/,"wrong-reservation":/ASSIGNMENT_SCOPE/,
      "wrong-child":/ASSIGNMENT_SCOPE/,"after-timeout":/ASSIGNMENT_TIME/,
      "frame-altered":/EVIDENCE_HASH/,"closure-altered":/ATTESTATION_SCOPE/,
      "extra-evidence":/EVIDENCE_INVENTORY/,"wrong-challenge":/ASSIGNMENT_SCOPE/};
   if(errors[mode]){
      assert.throws(invoke,errors[mode]);
      return {mode,refused:true};
   }
   const result=invoke();
   assert.equal(result.reservation,r4.reservation);
   assert.equal(Object.keys(result.fileSha256).length,6);
   await assert.rejects(attest,/PEER_ALREADY_USED/);
   assert.throws(invoke,/VERIFICATION_ALREADY_USED/);
   return {mode,verified:true,issuerReplayRefused:true,verifierReplayRefused:true,
      evidenceFiles:Object.keys(result.fileSha256).length};
}

(async()=>{
   const r4=JSON.parse(await fs.readFile(path.join(folder,"window-ready.json"),"utf8")).scope;
   const historical=JSON.parse((await fs.readFile(reportPath,"utf8")).replace(/^\uFEFF/,""));
   const child=historical.cases[0].witness;
   const bytes=Object.fromEntries(await Promise.all(names.map(async name=>
      [name,await fs.readFile(path.join(folder,"window-observed",name))])));
   const manifest=JSON.parse(bytes["manifest.json"]);
   assert.equal(historical.observedWindow.frameSha256,manifest.hashes.frameSha256);
   const fixture={ready:{operation:r4.operation,requestSha256:r4.requestSha256,session:manifest.session,
      challengeSha256:"1".repeat(64)},boot:"2".repeat(64),r4,child,bytes,
      now:Date.parse(JSON.parse(bytes["after.json"]).observedUTC)+1000};
   const cases=[];
   for(const mode of ["success","other-peer","other-assignment","wrong-reservation","wrong-child",
     "wrong-original","after-timeout","frame-altered","closure-altered","extra-evidence","wrong-challenge"])
      cases.push(await scenario(mode,fixture));
   console.log(JSON.stringify({schema:"BKL046-BN-peer-continuity-test-v641",cases,
      sourceWindowEvidenceFromActualWitness:true,readinessAndKeysSynthetic:true,
      admissionRequested:false,pixInsightStarted:false},null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
