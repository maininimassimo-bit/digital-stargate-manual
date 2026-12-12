"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");

const scope="BKL-046/BACKGROUND_NEUTRALIZATION/1719";
const handoff="BKL046_BN_WINDOW_ASSIGNMENT_V1";
const observed="BKL046_BN_WINDOW_ATTESTATION_V1";
const files=["manifest.json","action.json","after.json","frame.jpg","tree.txt","console.txt"];
const enc=o=>Buffer.from(JSON.stringify(o));
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const subset=(o,keys)=>Object.fromEntries(keys.map(k=>[k,o[k]]));
const isPin=(v)=>typeof v==="string"&&/^[a-f0-9]{64}$/.test(v);
const time=r=>Number.isSafeInteger(Date.parse(r))&&new Date(Date.parse(r)).toISOString()===r ? Date.parse(r) : NaN;
const shape=(o,f,label)=>assert.deepEqual(Object.keys(o).sort(),[...f].sort(),label);
const finiteTime=(v)=>{const t=time(v);assert(Number.isSafeInteger(t),"BN_WINDOW_TIMESTAMP");return t;};
const keyId=k=>sha(k.export({type:"spki",format:"der"}));

function parse(raw,limit=8192) {
   assert(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=limit,"BN_WINDOW_PACKET_SIZE");
   const value=JSON.parse(raw);
   assert(enc(value).equals(raw),"BN_WINDOW_PACKET_ENCODING");
   return value;
}
function sign(body,key) {
   assert.equal(key.asymmetricKeyType,"ed25519");
   return enc({body,signature:crypto.sign(null,enc(body),key).toString("base64")});
}
function unpack(raw,key) {
   const row=parse(raw);
   shape(row,["body","signature"],"BN_WINDOW_SIGNATURE_SHAPE");
   assert.equal(key.asymmetricKeyType,"ed25519");
   const signature=Buffer.from(row.signature,"base64");
   assert(signature.length===64&&signature.toString("base64")===row.signature,"BN_WINDOW_SIGNATURE_ENCODING");
   assert(crypto.verify(null,enc(row.body),key,signature),"BN_WINDOW_SIGNATURE_INVALID");
   return row.body;
}

function bindReadiness(ready,boot,peerPublic) {
   for(const name of ["requestSha256","challengeSha256"]) assert(isPin(ready[name]),"BN_LIVE_READINESS_REQUIRED");
   assert(isPin(boot)&&Number.isSafeInteger(ready.session)&&ready.session>0,"BN_WINDOW_BOOT_OR_SESSION");
   assert.match(ready.operation,/^[a-f0-9]{32}$/);
   return Object.freeze({...subset(ready,["operation","requestSha256","challengeSha256","session"]),
      boot,peerKeySha256:keyId(peerPublic)});
}

function exactIdentity(r4,child) {
   assert.match(r4.reservation,/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/);
   assert(isPin(r4.activeSha256)&&isPin(r4.originalSha256),"BN_WINDOW_R4_PINS");
   assert(Number.isSafeInteger(r4.pid)&&r4.pid>0&&Number.isSafeInteger(child.pid)&&child.pid>0&&
      r4.pid!==child.pid&&child.parentPid===r4.pid,"BN_WINDOW_CHILD_PARENT");
   for(const row of [r4,child]) assert.match(row.creationFiletime,/^[1-9][0-9]{16,18}$/);
   assert(BigInt(child.creationFiletime)>=BigInt(r4.creationFiletime)&&isPin(child.imageSha256),"BN_WINDOW_CHILD_IMAGE");
   return {reservation:r4.reservation,r4ActiveSha256:r4.activeSha256,r4OriginalSha256:r4.originalSha256,
      parent:subset(r4,["pid","creationFiletime"]),child:subset(child,["pid","creationFiletime","imageSha256"])};
}

function assignment({enrollment,r4,child,issuedUtc,expiresUtc,operatorPrivate}) {
   assert.equal(r4.operation,enrollment.operation);
   assert.equal(r4.requestSha256,enrollment.requestSha256);
   const started=finiteTime(issuedUtc), deadline=finiteTime(expiresUtc);
   assert(started<deadline&&deadline-started<=600000,"BN_WINDOW_ASSIGNMENT_TIME");
   return sign({schema:handoff,scope,...enrollment,...exactIdentity(r4,child),issuedUtc,expiresUtc},operatorPrivate);
}

function checkAssignment({assignmentRaw,operatorPublic,enrollment,r4,child,now}) {
   const body=unpack(assignmentRaw,operatorPublic);
   const expected={schema:handoff,scope,...enrollment,...exactIdentity(r4,child)};
   const {issuedUtc,expiresUtc,...bound}=body;
   assert.deepEqual(bound,expected,"BN_WINDOW_ASSIGNMENT_SCOPE");
   assert.equal(r4.operation,enrollment.operation);
   assert.equal(r4.requestSha256,enrollment.requestSha256);
   const issued=finiteTime(issuedUtc),expires=finiteTime(expiresUtc);
   assert(issued<=now+250&&now<expires&&issued<expires&&expires-issued<=600000,"BN_WINDOW_ASSIGNMENT_TIME");
   return body;
}

function evidence(expected,bytes) {
   shape(bytes,files,"BN_WINDOW_EVIDENCE_INVENTORY");
   const maximum={"frame.jpg":16<<20,"tree.txt":256<<10,"console.txt":64<<10};
   const fileSha256={};
   for(const name of files){
      const raw=bytes[name];
      assert(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=(maximum[name]??8192),"BN_WINDOW_EVIDENCE_SIZE");
      fileSha256[name]=sha(raw);
   }
   const manifest=parse(bytes["manifest.json"]),action=parse(bytes["action.json"]),after=parse(bytes["after.json"]);
   const identity={...subset(expected,["operation","reservation","requestSha256"]),...expected.child};
   for(const row of [manifest,action,after])
      assert.deepEqual(subset(row,Object.keys(identity)),identity,"BN_WINDOW_EVIDENCE_SCOPE");
   assert.equal(manifest.origin,"windows-observer");
   assert.equal(manifest.session,expected.session);
   assert.equal(manifest.parentPid,expected.parent.pid);
   assert.equal(action.hwnd,manifest.hwnd);
   assert.equal(after.hwnd,manifest.hwnd);
   assert.equal(action.action,"sky.click");
   assert.equal(after.windowAbsent,true);
   assert.deepEqual(manifest.hashes,{frameSha256:fileSha256["frame.jpg"],treeSha256:fileSha256["tree.txt"],
      consoleSha256:fileSha256["console.txt"]},"BN_WINDOW_EVIDENCE_HASH");
   const created=finiteTime(manifest.observedUTC),sent=finiteTime(action.sentUTC),gone=finiteTime(after.observedUTC);
   assert(finiteTime(expected.issuedUtc)-250<=created&&created<=sent&&sent<=gone&&
          gone<finiteTime(expected.expiresUtc),"BN_WINDOW_EVIDENCE_TIME");
   return {fileSha256,hwnd:manifest.hwnd,observedUTC:after.observedUTC};
}

function bindPeer({ready,boot,peerPrivate,operatorPublic}) {
   const peerPublic=crypto.createPublicKey(peerPrivate);
   const enrollment=bindReadiness(ready,boot,peerPublic);
   assert.notEqual(keyId(operatorPublic),enrollment.peerKeySha256,"BN_WINDOW_ROLE_COLLISION");
   let consumed=false;
   return {
      async attest({assignmentRaw,r4,child,readEvidence,now=Date.now}) {
         assert(!consumed,"BN_WINDOW_PEER_ALREADY_USED");
         const bound=checkAssignment({assignmentRaw,operatorPublic,enrollment,r4,child,now:now()});
         consumed=true;
         const facts=evidence(bound,await readEvidence());
         assert(now()<finiteTime(bound.expiresUtc),"BN_WINDOW_ASSIGNMENT_TIME");
         return sign({schema:observed,scope,...enrollment,assignmentSha256:sha(assignmentRaw),
            reservation:bound.reservation,child:bound.child,...facts},peerPrivate);
      }
   };
}

function bindVerifier({ready,boot,peerPublic,operatorPublic}) {
   const enrollment=bindReadiness(ready,boot,peerPublic);
   assert.notEqual(keyId(operatorPublic),enrollment.peerKeySha256,"BN_WINDOW_ROLE_COLLISION");
   let consumed=false;
   return {
      enrollment,
      verify({attestationRaw,assignmentRaw,r4,child,bytes,now=Date.now()}) {
         assert(!consumed,"BN_WINDOW_VERIFICATION_ALREADY_USED");
         const bound=checkAssignment({assignmentRaw,operatorPublic,enrollment,r4,child,now:now()});
         consumed=true;
         const returned=unpack(attestationRaw,peerPublic);
         const facts=evidence(bound,bytes);
         assert.deepEqual(returned,{schema:observed,scope,...enrollment,assignmentSha256:sha(assignmentRaw),
            reservation:bound.reservation,child:bound.child,...facts},"BN_WINDOW_ATTESTATION_SCOPE");
         return {sha256:sha(attestationRaw),reservation:bound.reservation,...facts};
      }
   };
}

module.exports={assignment,bindPeer,bindVerifier};
