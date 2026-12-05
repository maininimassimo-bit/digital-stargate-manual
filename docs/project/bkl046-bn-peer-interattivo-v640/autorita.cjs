"use strict";

const assert=require("node:assert/strict");
const {createHash,createPublicKey,randomBytes,verify}=require("node:crypto");

const scope="BKL-046/BACKGROUND_NEUTRALIZATION/1719";
const maxRequestMs=30*60*1000;
const maxPeerMs=15000;
const maxPeerClockSkewMs=250;
const sha=raw=>createHash("sha256").update(raw).digest("hex");
const encode=value=>Buffer.from(JSON.stringify(value));
const roles=["arb","rq","operator","peer"];

function fields(value,names,label) {
   assert(value!==null&&typeof value==="object"&&!Array.isArray(value),label);
   assert.deepEqual(Object.keys(value).sort(),[...names].sort(),label);
}
function decode(raw) {
   assert(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=8192,"BN_AUTHORITY_PACKET_SIZE");
   const value=JSON.parse(raw);
   assert(encode(value).equals(raw),"BN_AUTHORITY_NONCANONICAL_JSON");
   return value;
}
function pin(value) {
   assert.match(value,/^[a-f0-9]{64}$/);
   return value;
}
function timestamp(value) {
   assert.equal(typeof value,"string");
   const millis=Date.parse(value);
   assert(Number.isSafeInteger(millis)&&new Date(millis).toISOString()===value,"BN_AUTHORITY_UTC_REQUIRED");
   return millis;
}
function signature(value) {
   assert.equal(typeof value,"string");
   const raw=Buffer.from(value,"base64");
   assert(raw.length===64&&raw.toString("base64")===value,"BN_SIGNATURE_FORMAT");
   return raw;
}
function verifiedPacket(raw,key) {
   const row=decode(raw);
   fields(row,["body","signature"],"BN_SIGNED_PACKET_SHAPE");
   assert(verify(null,encode(row.body),key,signature(row.signature)),"BN_SIGNATURE_INVALID");
   return row.body;
}
function key(raw) {
   assert.equal(typeof raw,"string");
   const der=Buffer.from(raw,"base64");
   assert.equal(der.toString("base64"),raw,"BN_PUBLIC_KEY_ENCODING");
   const result=createPublicKey({key:der,format:"der",type:"spki"});
   assert.equal(result.asymmetricKeyType,"ed25519","BN_REVIEW_KEY_TYPE");
   assert(result.export({type:"spki",format:"der"}).equals(der),"BN_PUBLIC_KEY_ENCODING");
   return result;
}

function bindAuthority({trustRaw,expectedTrustPin,arbRaw,rqRaw,queryPeer,now=Date.now}) {
   assert.equal(sha(trustRaw),pin(expectedTrustPin),"BN_TRUST_ANCHOR_CHANGED");
   const trust=decode(trustRaw);
   fields(trust,["schema","scope","planSha256","matrixSha256","launcherSha256","boot","session","keys"],"BN_TRUST_SHAPE");
   assert.equal(trust.schema,"BKL046_BN_AUTHORITY_V1");
   assert.equal(trust.scope,scope);
   for(const name of ["planSha256","matrixSha256","launcherSha256","boot"]) pin(trust[name]);
   assert(Number.isInteger(trust.session)&&trust.session>0,"BN_INTERACTIVE_SESSION_REQUIRED");
   fields(trust.keys,roles,"BN_TRUST_ROLES");
   assert.equal(new Set(Object.values(trust.keys)).size,roles.length,"BN_REVIEW_ROLES_NOT_INDEPENDENT");
   const keys=Object.fromEntries(roles.map(role=>[role,key(trust.keys[role])]));
   assert.equal(typeof queryPeer,"function");
   const arb=verifiedPacket(arbRaw,keys.arb),rq=verifiedPacket(rqRaw,keys.rq);
   function review(body,role) {
      fields(body,["schema","role","scope","decision","planSha256","matrixSha256","launcherSha256",
         "reviewedUtc","arbSha256"],"BN_REVIEW_SHAPE");
      assert.equal(body.schema,"BKL046_BN_REVIEW_V1");
      assert.equal(body.role,role);
      assert.equal(body.scope,scope);
      assert.equal(body.decision,"APPROVED","BN_REVIEW_NOT_APPROVED");
      for(const field of ["planSha256","matrixSha256","launcherSha256"])
         assert.equal(body[field],trust[field],"BN_REVIEW_SUBJECT_CHANGED");
      return timestamp(body.reviewedUtc);
   }
   const arbAt=review(arb,"ARB"), rqAt=review(rq,"RQ");
   const arbSha256=sha(arbRaw),rqSha256=sha(rqRaw);
   assert.equal(arb.arbSha256,null,"BN_ARB_CANNOT_REFER_TO_ITSELF");
   assert.equal(rq.arbSha256,arbSha256,"BN_RQ_ARB_RECEIPT_MISMATCH");
   assert(rqAt>=arbAt,"BN_REVIEW_ORDER");
   const seen=new Set();

   async function verifyReviewsAndInteractivePeer(raw,data,providedPin) {
      assert.equal(sha(raw),pin(providedPin),"BN_REQUEST_PIN_CHANGED");
      const request=decode(raw);
      assert(encode(data).equals(raw),"BN_REQUEST_DIFFERENT_OBJECT");
      fields(request,["schema","operation","scope","planSha256","arbSha256","rqSha256","boot","session",
         "issuedUtc","expiresUtc","signature"],"BN_REQUEST_SHAPE");
      const {signature:proof,...body}=request;
      assert(verify(null,encode(body),keys.operator,signature(proof)),"BN_OPERATOR_SIGNATURE_INVALID");
      assert.equal(body.schema,"BKL046_BN_RUN_REQUEST_V1");
      assert.match(body.operation,/^[a-f0-9]{32}$/);
      assert.equal(body.scope,scope);
      assert.equal(body.planSha256,trust.planSha256,"BN_REQUEST_PLAN_CHANGED");
      assert.equal(body.arbSha256,arbSha256,"BN_REQUEST_ARB_CHANGED");
      assert.equal(body.rqSha256,rqSha256,"BN_REQUEST_RQ_CHANGED");
      assert.equal(body.boot,trust.boot,"BN_REQUEST_BOOT_CHANGED");
      assert.equal(body.session,trust.session,"BN_REQUEST_SESSION_CHANGED");
      const issued=timestamp(body.issuedUtc), expires=timestamp(body.expiresUtc), started=now();
      assert(rqAt<=issued&&issued<=started&&started<expires&&0<expires-issued&&expires-issued<=maxRequestMs,
         "BN_REQUEST_TIME_INVALID");
      assert(!seen.has(body.operation),"BN_REQUEST_ALREADY_USED");
      seen.add(body.operation);
      const challenge={schema:"BKL046_BN_PEER_CHALLENGE_V1", scope,
         operation:body.operation,requestSha256:providedPin,planSha256:trust.planSha256,
         boot:trust.boot,session:trust.session,nonce:randomBytes(32).toString("hex"),
         expiresUtc:new Date(Math.min(expires,started+maxPeerMs)).toISOString()};
      const challengeRaw=encode(challenge);
      const controller=new AbortController();
      let timer;
      const wait=new Promise((_,reject)=>{
         timer=setTimeout(()=>{
            controller.abort();
            reject(Error("BN_PEER_QUERY_TIMEOUT"));
         },timestamp(challenge.expiresUtc)-started);
      });
      const response=verifiedPacket(await Promise.race([
         Promise.resolve().then(()=>queryPeer(Buffer.from(challengeRaw),controller.signal)),wait
      ]).finally(()=>clearTimeout(timer)),keys.peer);
      fields(response,["schema","scope","challengeSha256","operation","requestSha256","boot","session","observedUtc",
         "captureReady"],"BN_PEER_RESPONSE_SHAPE");
      assert.equal(response.schema,"BKL046_BN_PEER_READY_V1");
      assert.equal(response.scope,scope);
      assert.equal(response.challengeSha256,sha(challengeRaw),"BN_PEER_CHALLENGE_CHANGED");
      for(const field of ["operation","requestSha256","boot","session"])
         assert.equal(response[field],challenge[field],"BN_PEER_SCOPE_CHANGED");
      assert.equal(response.captureReady,true,"BN_PEER_CAPTURE_UNAVAILABLE");
      const observed=timestamp(response.observedUtc), completed=now();
      assert(started-maxPeerClockSkewMs<=observed&&observed<=completed+maxPeerClockSkewMs&&completed<timestamp(challenge.expiresUtc),
         "BN_PEER_READINESS_EXPIRED");
      return {requestSha256:providedPin,operation:body.operation,session:body.session,expiresUtc:challenge.expiresUtc,
         challengeSha256:response.challengeSha256};
   }
   return {verifyReviewsAndInteractivePeer};
}

module.exports={bindAuthority};
