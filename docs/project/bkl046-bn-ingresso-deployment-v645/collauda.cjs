"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {bindDeployment}=require("./deployment.cjs");
const enc=o=>Buffer.from(JSON.stringify(o));
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const signed=(body,key)=>enc({body,signature:crypto.sign(null,enc(body),key.privateKey).toString("base64")});
const publicDer=key=>key.publicKey.export({format:"der",type:"spki"}).toString("base64");
const scope="BKL-046/BACKGROUND_NEUTRALIZATION/1719";
const [archive,boot,sessionText]=process.argv.slice(2);
const pin=f=>sha(fs.readFileSync(f));
const authorityPath=path.join(archive,"BKL046-BN-peer-interattivo-v640","autorita.cjs");
assert.equal(pin(authorityPath),"d14d5c1cf045aa06c6f7a87c3fec323bcc3190b03a39494623b897976d5745c9");
const {bindAuthority}=require(authorityPath);
const launcherPath=path.join(archive,"BKL046-BN-launcher-firma-v644","launcher.cjs");
const {audit}=require(launcherPath);
const dependencies=path.dirname(path.dirname(path.dirname(process.execPath)));
const pi="C:/Program Files/PixInsight/bin/PixInsight.exe";
const actual={
   host:process.env.COMPUTERNAME.toUpperCase(),boot,session:Number(sessionText),
   planSha256:pin(path.join(archive,"BKL046-BN-dossier-deployment-v643","dossier.json")),
   matrixSha256:pin(path.join(archive,"BKL046-BN-passaggio-build-v592","matrice-prova.json")),
   launcherSha256:pin(launcherPath),nodeSha256:pin(process.execPath),
   pythonSha256:pin(path.join(dependencies,"python","python.exe")),pixInsightSha256:pin(pi),
   observerSha256:pin(path.join(archive,"BKL046-BN-dossier-deployment-v643","osservatore-nativo.cjs"))
};
const base=Date.now();
const at=offset=>new Date(base+offset).toISOString();

async function test(mode) {
   const roles=["arb","rq","operator","peer"];
   const keys=Object.fromEntries(roles.map(role=>[role,crypto.generateKeyPairSync("ed25519")]));
   const subject={scope,planSha256:actual.planSha256,matrixSha256:actual.matrixSha256,launcherSha256:actual.launcherSha256};
   const trust={schema:"BKL046_BN_AUTHORITY_V1",...subject,boot,session:actual.session,
      keys:Object.fromEntries(roles.map(role=>[role,publicDer(keys[role])]))};
   if(mode==="wrong-trust-scope")trust.launcherSha256="4".repeat(64);
   const trustRaw=enc(trust);
   const review={schema:"BKL046_BN_REVIEW_V1",...subject,decision:"APPROVED"};
   const arbRaw=signed({...review,role:"ARB",reviewedUtc:at(-3000),arbSha256:null},keys.arb);
   const rqRaw=signed({...review,role:"RQ",reviewedUtc:at(-2000),arbSha256:sha(arbRaw)},keys.rq);
   const deadline=mode==="expired-deployment"?-50:40000;
   const descriptor={schema:"BKL046_BN_DEPLOYMENT_V1",scope,...actual,trustSha256:sha(trustRaw),
      arbSha256:sha(arbRaw),rqSha256:sha(rqRaw),validFromUtc:at(-4000),expiresUtc:at(deadline)};
   if(mode==="wrong-descriptor-scope")descriptor.scope="BKL-046/STREAM34";
   const descriptorRaw=enc(descriptor);
   let now=base,queries=0;
   const args={descriptorRaw,expectedDescriptorSha256:mode==="wrong-anchor"?"0".repeat(64):sha(descriptorRaw),
      trustRaw:mode==="wrong-trust-bytes"?Buffer.concat([trustRaw,Buffer.from(" ")]):trustRaw,
      arbRaw:mode==="wrong-arb-bytes"?Buffer.concat([arbRaw,Buffer.from(" ")]):arbRaw,rqRaw,
      actual:{...actual},operatorPrivate:(mode==="wrong-operator-key"?keys.peer:keys.operator).privateKey,
      bindAuthority,now:()=>now,queryPeer:async challenge=>{
         queries++;
         const value=JSON.parse(challenge);
         return signed({schema:"BKL046_BN_PEER_READY_V1",scope,challengeSha256:sha(challenge),
            operation:value.operation,requestSha256:value.requestSha256,boot:value.boot,session:value.session,
            observedUtc:at(0),captureReady:true},keys.peer);
      }};
   if(mode==="changed-launcher")args.actual.launcherSha256="5".repeat(64);
   if(mode==="changed-observer")args.actual.observerSha256="6".repeat(64);
   if(mode==="changed-session")args.actual.session++;
   const rejected={"wrong-anchor":/ANCHOR_CHANGED/,"wrong-descriptor-scope":/WRONG_SCOPE/,
      "wrong-trust-bytes":/TRUST_CHANGED/,"wrong-arb-bytes":/ARB_CHANGED/,"wrong-trust-scope":/TRUST_SCOPE/,
      "wrong-operator-key":/OPERATOR_SIGNER_CHANGED/,"expired-deployment":/EXPIRED_OR_NOT_STARTED/,
      "changed-launcher":/RUNTIME_CHANGED:launcherSha256/,"changed-observer":/RUNTIME_CHANGED:observerSha256/,
      "changed-session":/RUNTIME_CHANGED:session/}[mode];
   if(rejected){
      assert.throws(()=>bindDeployment(args),rejected);
      assert.equal(queries,0);
      return {mode,refused:true,queries};
   }
   const ingress=bindDeployment(args);
   const request={schema:"BKL046_BN_RUN_REQUEST_V1",operation:"1".repeat(32),scope,planSha256:actual.planSha256,
      arbSha256:sha(arbRaw),rqSha256:sha(rqRaw),boot,session:actual.session,issuedUtc:at(-1000),
      expiresUtc:at(mode==="request-outlives-deployment"?50000:20000)};
   const data={...request,signature:crypto.sign(null,enc(request),keys.operator.privateKey).toString("base64")};
   const raw=enc(data),invoke=()=>ingress.verifyReviewsAndInteractivePeer(raw,data,sha(raw));
   if(mode==="request-outlives-deployment"||mode==="deployment-expired-after-bind"){
      if(mode==="deployment-expired-after-bind")now+=41000;
      await assert.rejects(invoke,mode==="request-outlives-deployment"?/REQUEST_OUTLIVES_DEPLOYMENT/:/EXPIRED_OR_NOT_STARTED/);
      assert.equal(queries,0);
      return {mode,refused:true,queries};
   }
   const receipt=await invoke();
   assert.equal(receipt.deploymentSha256,sha(descriptorRaw));
   assert.equal(receipt.session,actual.session);
   await assert.rejects(invoke,/DEPLOYMENT_REQUEST_ALREADY_ATTEMPTED/);
   assert.equal(queries,1);
   return {mode,refused:false,queries,replayRefused:true};
}

(async()=>{
   const before=audit();
   assert.equal(before.canRequestAdmission,false);
   const results=[];
   for(const mode of ["success","wrong-anchor","wrong-descriptor-scope","wrong-trust-bytes","wrong-arb-bytes",
     "wrong-trust-scope","wrong-operator-key","expired-deployment","changed-launcher","changed-observer","changed-session",
     "request-outlives-deployment","deployment-expired-after-bind"])results.push(await test(mode));
   console.log(JSON.stringify({schema:"BKL046-BN-deployment-entry-test-v645",results,
      actualRuntimePinsRead:true,temporaryKeys:true,actualPeerPresent:false,validationInstalled:false,
      canonicalPreflight:before,admissionRequested:false,pixInsightStarted:false},null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
