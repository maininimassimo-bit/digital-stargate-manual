"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");

const names=["manifest.json","action.json","after.json","frame.jpg","tree.txt","console.txt"];
const cap={"frame.jpg":16<<20,"tree.txt":256<<10,"console.txt":64<<10};
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const pat=/^[a-f0-9]{64}$/;
const unixEpoch=116444736000000000n;

function bounded(folder,name,limit) {
   const file=path.join(folder,name);
   const item=fs.lstatSync(file);
   assert(item.isFile()&&!item.isSymbolicLink()&&item.size>0&&item.size<=limit,"BN_INVALID_EVIDENCE_FILE");
   const raw=fs.readFileSync(file);
   assert(raw.length===item.size&&raw.length<=limit,"BN_EVIDENCE_LENGTH_CHANGED");
   return raw;
}
function snapshot(folder) {
   const evidence=path.join(folder,"window-observed");
   assert.deepEqual(fs.readdirSync(evidence).sort(),[...names].sort(),"BN_WINDOW_EVIDENCE_INVENTORY");
   return Object.fromEntries(names.map(name=>[name,bounded(evidence,name,cap[name]??8192)]));
}
function persist(folder,name,raw) {
   const handle=fs.openSync(path.join(folder,name),"wx");
   try{fs.writeFileSync(handle,raw);fs.fsyncSync(handle);}
   finally{fs.closeSync(handle);}
   assert(bounded(folder,name,8192).equals(raw),"BN_RELEASE_EVIDENCE_REREAD");
}
async function waitFor(folder,name,maxBytes,until,now) {
   while(now()<until) {
      try { return bounded(folder,name,maxBytes); }
      catch(error){if(error.code!=="ENOENT") throw error;}
      await new Promise(resolve=>setTimeout(resolve,200));
   }
   throw Error("BN_WINDOW_EVIDENCE_TIMEOUT:"+name);
}

function bindWindowGate({continuity,ready,boot,peerPublic,operatorPublic,operatorPrivate,now=Date.now}) {
   const verifier=continuity.bindVerifier({ready,boot,peerPublic,operatorPublic});
   assert.equal(ready.session,verifier.enrollment.session);
   let prepared, phase="ready";
   function assign({folder,operation,reservation,active,original,identity}) {
      assert.equal(phase,"ready");
      phase="assigning";
      assert.equal(operation,ready.operation);
      assert.match(reservation,/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/);
      const parentPin=sha(original),activePin=sha(active);
      prepared=(async()=>{
         const file=await waitFor(folder,"window-ready.json",8192,now()+30000,now);
         const {scope,child,session,captureMode,folder:recorded}=JSON.parse(file);
         assert.equal(scope.protocol,"BKL046_BN_PARENT_BARRIER_V1");
         assert.deepEqual([scope.operation,scope.reservation,scope.requestSha256,scope.pid,scope.callerPid,
            scope.creationFiletime,scope.activeSha256,scope.originalSha256],
            [operation,reservation,ready.requestSha256,identity.pid,identity.callerPid,
             identity.creationFiletime,activePin,parentPin],"BN_WINDOW_ASSIGNMENT_MISMATCH");
         assert.equal(session,ready.session);
         assert.equal(captureMode,"native");
         assert.equal(path.resolve(recorded).toLowerCase(),path.resolve(folder).toLowerCase());
         const started=now();
         const assignmentRaw=continuity.assignment({enrollment:verifier.enrollment,r4:scope,child,
            issuedUtc:new Date(started).toISOString(),expiresUtc:new Date(started+600000).toISOString(),
            operatorPrivate});
         const pending="peer-assignment-pending.json";
         persist(folder,pending,assignmentRaw);
         fs.renameSync(path.join(folder,pending),path.join(folder,"peer-assignment.json"));
         return {folder,scope,child,assignmentRaw};
      })();
      prepared.catch(()=>{});
      return prepared;
   }

   async function verify({record}) {
      assert.equal(phase,"assigning");
      phase="verifying";
      const issued=await prepared;
      assert.deepEqual(record.scope,issued.scope,"BN_CUSTODY_ASSIGNMENT_SCOPE_CHANGED");
      const child=record.witness;
      for(const field of ["pid","creationFiletime","parentPid","imageSha256"])
         assert.equal(child[field],issued.child[field],"BN_CUSTODY_ORIGINAL_CHILD_CHANGED");
      assert.equal(child.exitCode,0,"BN_CUSTODY_CHILD_NONZERO");
      assert(BigInt(child.exitFiletime)>BigInt(child.creationFiletime),"BN_CUSTODY_CHILD_EXIT_TIME");
      const attestationRaw=await waitFor(issued.folder,"peer-attestation.json",8192,now()+30000,now);
      assert(bounded(issued.folder,"peer-assignment.json",8192).equals(issued.assignmentRaw),
         "BN_WINDOW_ASSIGNMENT_CHANGED");
      const bytes=snapshot(issued.folder);
      const checked=verifier.verify({attestationRaw,assignmentRaw:issued.assignmentRaw,r4:record.scope,child,bytes,now});
      const sent=Date.parse(JSON.parse(bytes["action.json"]).sentUTC);
      assert(BigInt(child.exitFiletime)>=BigInt(sent)*10000n+unixEpoch,"BN_CUSTODY_CHILD_EXIT_BEFORE_CLOSE");
      phase="verified";
      return ({finish(custody) {
         assert.equal(phase,"verified");
         phase="finished";
         const r4=record.scope;
         assert.deepEqual([custody.operation,custody.reservation,custody.requestSha256,custody.parentPid,
            custody.parentCreationFiletime,custody.verifiedXisfCount,custody.completedCaseRecords],
            [r4.operation,r4.reservation,r4.requestSha256,r4.pid,r4.creationFiletime,24,24],"BN_CUSTODY_COUNT_OR_SCOPE");
         assert.equal(custody.kind,"observed-candidate");
         assert.deepEqual(custody.windowOriginalExit,child,"BN_CUSTODY_ORIGINAL_CHILD_CHANGED");
         assert.equal(custody.window.session,ready.session);
         assert.equal(custody.window.hwnd,checked.hwnd);
         assert.equal(custody.window.frameSha256,checked.fileSha256["frame.jpg"]);
         assert.equal(custody.window.consoleSha256,checked.fileSha256["console.txt"]);
         assert.equal(custody.window.treeSha256,checked.fileSha256["tree.txt"]);
         for(const [name,value] of Object.entries(snapshot(issued.folder)))
            assert.equal(sha(value),checked.fileSha256[name],"BN_WINDOW_EVIDENCE_CHANGED_AFTER_COLLECT");
         assert(bounded(issued.folder,"peer-attestation.json",8192).equals(attestationRaw),
            "BN_PEER_ATTESTATION_CHANGED_AFTER_COLLECT");
         assert.match(custody.archiveSha256,pat);
         const raw=Buffer.from(JSON.stringify({schema:"BKL046_BN_RELEASE_EVIDENCE_V1",
            operation:r4.operation,reservation:r4.reservation,requestSha256:r4.requestSha256,
            custodySha256:custody.archiveSha256,assignmentSha256:sha(issued.assignmentRaw),
            peerAttestationSha256:checked.sha256,challengeSha256:ready.challengeSha256,
            windowFileSha256:checked.fileSha256}));
         persist(issued.folder,"release-evidence.json",raw);
         return {...custody,archiveSha256:sha(raw),artifactCustodySha256:custody.archiveSha256};
      }});
   }

   return {assign,verify};
}

module.exports={bindWindowGate};
