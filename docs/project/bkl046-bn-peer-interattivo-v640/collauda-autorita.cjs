"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const {bindAuthority}=require("./autorita.cjs");
const encode=x=>Buffer.from(JSON.stringify(x));
const sha=x=>crypto.createHash("sha256").update(x).digest("hex");
const signed=(body,key)=>encode({body,signature:crypto.sign(null,encode(body),key.privateKey).toString("base64")});
const keyNames=["arb","rq","operator","peer"];
const publicKey=key=>key.publicKey.export({format:"der",type:"spki"}).toString("base64");
const scope="BKL-046/BACKGROUND_NEUTRALIZATION/1719";
const base=Date.parse("2026-12-02T15:00:00.000Z");
const stamp=offset=>new Date(base+offset).toISOString();

async function test(mode) {
   const keys=Object.fromEntries(keyNames.map(role=>[role,crypto.generateKeyPairSync("ed25519")]));
   const trust={schema:"BKL046_BN_AUTHORITY_V1",scope,planSha256:"1".repeat(64),matrixSha256:"2".repeat(64),
      launcherSha256:"3".repeat(64),boot:"4".repeat(64),session:2,
      keys:Object.fromEntries(keyNames.map(role=>[role,publicKey(keys[role])]))};
   if(mode==="duplicate-role") trust.keys.rq=trust.keys.arb;
   const trustRaw=encode(trust);
   const fields={schema:"BKL046_BN_REVIEW_V1",scope,decision:"APPROVED",planSha256:trust.planSha256,
      matrixSha256:trust.matrixSha256,launcherSha256:trust.launcherSha256};
   const arb=signed({...fields,role:"ARB",reviewedUtc:stamp(-3000),arbSha256:null},keys.arb);
   const rqBody={...fields,role:"RQ",reviewedUtc:stamp(mode==="review-order"?-4000:-2000),arbSha256:sha(arb)};
   if(mode==="wrong-matrix") rqBody.matrixSha256="8".repeat(64);
   if(mode==="wrong-arb-receipt") rqBody.arbSha256="8".repeat(64);
   if(mode==="review-refused") rqBody.decision="REJECTED";
   const rq=signed(rqBody,mode==="wrong-review-key"?keys.operator:keys.rq);
   let now=base,queries=0;
   const args={trustRaw,expectedTrustPin:mode==="wrong-trust-pin"?"0".repeat(64):sha(trustRaw),
      arbRaw:arb,rqRaw:rq,now:()=>now,queryPeer:async (raw,signal)=>{
         assert.equal(signal.aborted,false);
         const row=JSON.parse(raw);
         queries++;
         const answer={schema:"BKL046_BN_PEER_READY_V1",scope,challengeSha256:sha(raw),operation:row.operation,
            requestSha256:row.requestSha256,boot:row.boot,session:row.session,observedUtc:stamp(0),captureReady:true};
         if(mode==="wrong-challenge") answer.challengeSha256="0".repeat(64);
         if(mode==="wrong-peer-session") answer.session=1;
         if(mode==="peer-not-ready") answer.captureReady=false;
         if(mode==="late-peer") now+=15001;
         if(mode==="clock-skew-valid") answer.observedUtc=stamp(120);
         if(mode==="clock-skew-invalid") answer.observedUtc=stamp(251);
         if(mode==="peer-query-timeout") return new Promise(()=>{});
         return signed(answer,mode==="wrong-peer-key"?keys.arb:keys.peer);
      }};
   const configErrors={"duplicate-role":/INDEPENDENT/,"wrong-trust-pin":/TRUST_ANCHOR_CHANGED/,
      "review-order":/REVIEW_ORDER/,"wrong-matrix":/REVIEW_SUBJECT_CHANGED/,
      "wrong-arb-receipt":/RQ_ARB_RECEIPT_MISMATCH/,"review-refused":/REVIEW_NOT_APPROVED/,
      "wrong-review-key":/SIGNATURE_INVALID/};
   if(configErrors[mode]){
      assert.throws(()=>bindAuthority(args),configErrors[mode]);
      assert.equal(queries,0);
      return {mode,refused:true,queries};
   }
   const authority=bindAuthority(args);
   const request={schema:"BKL046_BN_RUN_REQUEST_V1",operation:"5".repeat(32),scope,
      planSha256:trust.planSha256,arbSha256:sha(arb),rqSha256:sha(rq),boot:trust.boot,session:trust.session,
      issuedUtc:stamp(-1000),expiresUtc:stamp(mode==="expired-request"?-1:mode==="peer-query-timeout"?40:20000)};
   if(mode==="wrong-request-boot") request.boot="0".repeat(64);
   if(mode==="wrong-request-session") request.session=1;
   let signer=mode==="wrong-operator"?keys.peer:keys.operator;
   const body={...request,signature:crypto.sign(null,encode(request),signer.privateKey).toString("base64")};
   const raw=mode==="duplicate-json-field"?Buffer.from(encode(body).toString().replace('{"schema":','{"session":2,"schema":')):encode(body);
   const invoke=()=>authority.verifyReviewsAndInteractivePeer(raw,body,sha(raw));
   const errors={"expired-request":/REQUEST_TIME_INVALID/,"wrong-request-boot":/REQUEST_BOOT_CHANGED/,
      "wrong-request-session":/REQUEST_SESSION_CHANGED/,"wrong-operator":/OPERATOR_SIGNATURE_INVALID/,
      "duplicate-json-field":/NONCANONICAL_JSON/,"wrong-challenge":/PEER_CHALLENGE_CHANGED/,
      "wrong-peer-session":/PEER_SCOPE_CHANGED/,"peer-not-ready":/PEER_CAPTURE_UNAVAILABLE/,
      "late-peer":/PEER_READINESS_EXPIRED/,"wrong-peer-key":/SIGNATURE_INVALID/,
      "clock-skew-invalid":/PEER_READINESS_EXPIRED/,"peer-query-timeout":/PEER_QUERY_TIMEOUT/};
   if(errors[mode]){
      await assert.rejects(invoke,errors[mode]);
      return {mode,refused:true,queries};
   }
   const result=await invoke();
   assert.equal(result.requestSha256,sha(raw));
   assert.equal(result.session,2);
   await assert.rejects(invoke,/REQUEST_ALREADY_USED/);
   assert.equal(queries,1);
   return {mode,refused:false,replayRefused:true,queries};
}

(async()=>{
   const cases=[];
   for(const name of ["valid","clock-skew-valid","clock-skew-invalid","duplicate-role","wrong-trust-pin","review-order","wrong-matrix",
      "wrong-arb-receipt","review-refused","wrong-review-key","expired-request","wrong-request-boot",
      "wrong-request-session","wrong-operator","duplicate-json-field","wrong-challenge","wrong-peer-session",
      "peer-not-ready","late-peer","wrong-peer-key","peer-query-timeout"]) cases.push(await test(name));
   console.log(JSON.stringify({schema:"BKL046-BN-candidate-authority-test-v639",cases,
      ephemeralKeys:true,actualPeerPresent:false,productionAuthorityInstalled:false,
      admissionRequested:false,pixInsightStarted:false},null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
