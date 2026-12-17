"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs/promises");
const os=require("node:os");
const path=require("node:path");
const {bindWindowGate}=require("./vincolo-finestra.cjs");
const {audit,startReviewed}=require("./launcher.cjs");
const [archive,stage,dossier]=process.argv.slice(2);
const sha=b=>crypto.createHash("sha256").update(b).digest("hex");
const enc=o=>Buffer.from(JSON.stringify(o));
const names=["manifest.json","action.json","after.json","frame.jpg","tree.txt","console.txt"];

async function scenario(mode,fixture,continuity) {
   const dir=await fs.mkdtemp(path.join(os.tmpdir(),"bkl046-v644-"));
   try{
      const {begin,child,active,original,custody,ready,bytes}=fixture;
      const operator=crypto.generateKeyPairSync("ed25519");
      const peer=crypto.generateKeyPairSync("ed25519");
      const other=crypto.generateKeyPairSync("ed25519");
      const operatorPublic=operator.publicKey;
      const boot="9".repeat(64);
      const keys={ready,boot,operatorPublic,peerPublic:peer.publicKey,operatorPrivate:operator.privateKey};
      const peerBinding=continuity.bindPeer({ready,boot,operatorPublic,peerPrivate:peer.privateKey});
      let time=Date.parse(JSON.parse(bytes["manifest.json"]).observedUTC)-100;
      const now=()=>time;
      const gate=bindWindowGate({continuity,...keys,now});
      const {scope}=begin;
      const assigned={folder:dir,operation:scope.operation,reservation:scope.reservation,active,original,
                     identity:{pid:scope.pid,callerPid:scope.callerPid,creationFiletime:scope.creationFiletime}};
      if(mode==="wrong-ready"){assigned.identity.pid++;}
      await fs.writeFile(path.join(dir,"window-ready.json"),enc({...begin,session:ready.session,captureMode:"native",folder:dir}));
      await fs.mkdir(path.join(dir,"window-observed"));
      for(const name of names) await fs.writeFile(path.join(dir,"window-observed",name),bytes[name]);
      const assignmentReady=gate.assign(assigned);
      const parentRecord={scope,witness:child};
      const receipt=path.join(dir,"release-evidence.json");
      if(mode==="wrong-ready"){
         await assert.rejects(gate.verify({record:parentRecord}),/BN_WINDOW_ASSIGNMENT_MISMATCH/);
         await assert.rejects(fs.access(receipt),{code:"ENOENT"});
         return {mode,refused:true,releaseEvidence:false};
      }
      await assignmentReady;
      const assignedFile=path.join(dir,"peer-assignment.json");
      const proofRequest=await fs.readFile(assignedFile);
      time=Date.parse(JSON.parse(bytes["after.json"]).observedUTC)+100;
      let proof=await peerBinding.attest({assignmentRaw:proofRequest,r4:scope,child:begin.child,
                                         readEvidence:async()=>bytes,now});
      if(mode==="invalid-peer"){
         const packet=JSON.parse(proof);
         packet.signature=crypto.sign(null,enc(packet.body),other.privateKey).toString("base64");
         proof=enc(packet);
      }
      if(mode==="changed-assignment") await fs.appendFile(assignedFile," ");
      await fs.writeFile(path.join(dir,"peer-attestation.json"),proof);
      if(mode==="changed-child")parentRecord.witness={...child,pid:child.pid+1};
      const errors={"invalid-peer":/SIGNATURE_INVALID/,"changed-assignment":/BN_WINDOW_ASSIGNMENT_CHANGED/,
         "changed-child":/BN_CUSTODY_ORIGINAL_CHILD_CHANGED/};
      if(errors[mode]){
         await assert.rejects(gate.verify({record:parentRecord}),errors[mode]);
         await assert.rejects(fs.access(receipt),{code:"ENOENT"});
         return {mode,refused:true,releaseEvidence:false};
      }
      const verified=await gate.verify({record:parentRecord});
      if(mode==="changed-after-custody") await fs.appendFile(path.join(dir,"window-observed","action.json")," ");
      if(mode==="attestation-changed-after-custody") await fs.appendFile(path.join(dir,"peer-attestation.json")," ");
      if(mode==="partial-custody"||mode==="changed-after-custody"||mode==="attestation-changed-after-custody"){
         const modified=mode==="partial-custody"?{...custody,verifiedXisfCount:23}:custody;
         const expected={"partial-custody":/COUNT_OR_SCOPE/,"changed-after-custody":/EVIDENCE_CHANGED_AFTER_COLLECT/,
                        "attestation-changed-after-custody":/ATTESTATION_CHANGED_AFTER_COLLECT/}[mode];
         assert.throws(()=>verified.finish(modified),expected);
         await assert.rejects(fs.access(receipt),{code:"ENOENT"});
         return {mode,refused:true,releaseEvidence:false};
      }
      const sealed=verified.finish(custody);
      const raw=await fs.readFile(receipt);
      assert.equal(sealed.archiveSha256,sha(raw));
      assert.equal(sealed.artifactCustodySha256,custody.archiveSha256);
      assert.equal(JSON.parse(raw).peerAttestationSha256,sha(proof));
      assert.throws(()=>verified.finish(custody));
      return {mode,refused:false,releaseEvidence:true,receiptSha256:sealed.archiveSha256};
   } finally {await fs.rm(dir,{recursive:true});}
}

(async()=>{
   const base=path.join(archive,"BKL046-BN-peer-R4-v642");
   const report=JSON.parse((await fs.readFile(path.join(base,"riscontro-completo.json"),"utf8")).replace(/^\uFEFF/,""));
   const continuity=require(path.join(base,"continuita.cjs"));
   const begin=JSON.parse(await fs.readFile(path.join(stage,"window-ready.json")));
   const child=report.cases[0].witness;
   const bytes=Object.fromEntries(await Promise.all(names.map(async name=>
      [name,await fs.readFile(path.join(stage,"window-observed",name))])));
   const active=await fs.readFile(path.join(dossier,"acquired.json"));
   const original=await fs.readFile(path.join(dossier,"original.json"));
   const rawCustody=await fs.readFile(path.join(stage,"verified-fixture-custody.json"));
   const custody={...JSON.parse(rawCustody),archiveSha256:sha(rawCustody),kind:"observed-candidate",
      parentPid:begin.scope.pid,parentCreationFiletime:begin.scope.creationFiletime,windowOriginalExit:child};
   const ready=report.preflight;
   const fixture={begin,child,active,original,custody,ready,bytes};
   const cases=[];
   for(const mode of ["success","wrong-ready","invalid-peer","changed-assignment","changed-child",
      "partial-custody","changed-after-custody","attestation-changed-after-custody"])cases.push(await scenario(mode,fixture,continuity));
   const preflight=audit();
   assert.equal(preflight.canRequestAdmission,false);
   await assert.rejects(startReviewed(enc({operation:"1".repeat(32)})),
      /R4_RESERVATION_RETAINED.*BN_REVIEW_AND_LIVE_OBSERVER_AUTHORITY_UNAVAILABLE/);
   console.log(JSON.stringify({schema:"BKL046-BN-signed-launcher-integration-test-v644",cases,
      sourceWindowAndR4RecordsFromWitness:true,signaturesAndNativeMetadataSimulated:true,
      preflight,admissionRequested:false,pixInsightStarted:false},null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
