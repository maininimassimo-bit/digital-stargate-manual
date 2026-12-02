"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs/promises");
const os=require("node:os");
const path=require("node:path");
const {bindProviderSnapshot}=require("./provider.cjs");
const {verifyPublicDeployment,bindOperator}=require("./deployment.cjs");
const {audit,startReviewed}=require("./launcher.cjs");
const {measure}=require("./ingresso.cjs");
const archive=process.argv[2];
const {bindAuthority}=require(path.join(archive,"BKL046-BN-peer-interattivo-v640","autorita.cjs"));
const scope="BKL-046/BACKGROUND_NEUTRALIZATION/1719";
const enc=x=>Buffer.from(JSON.stringify(x));
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const signed=(body,key)=>enc({body,signature:crypto.sign(null,enc(body),key.privateKey).toString("base64")});
const publicDer=key=>key.publicKey.export({format:"der",type:"spki"}).toString("base64");
const dependencies=path.dirname(path.dirname(path.dirname(process.execPath)));
const base=Date.now();
const at=offset=>new Date(base+offset).toISOString();
const providerCode=Buffer.from(
   'globalThis.fixture647.loaded++;module.exports={bindProvider(){globalThis.fixture647.bound++;return globalThis.fixture647.state;}};');

async function scenario(mode,actual) {
   const folder=await fs.mkdtemp(path.join(os.tmpdir(),"bkl046-v647-"));
   try{
      const names=["arb","rq","operator","peer"];
      const keys=Object.fromEntries(names.map(role=>[role,crypto.generateKeyPairSync("ed25519")]));
      const binding={scope,planSha256:actual.planSha256,matrixSha256:actual.matrixSha256,launcherSha256:actual.launcherSha256};
      const review={schema:"BKL046_BN_REVIEW_V1",...binding,decision:"APPROVED"};
      const trustRaw=enc({schema:"BKL046_BN_AUTHORITY_V1",...binding,boot:actual.boot,session:actual.session,
         keys:Object.fromEntries(names.map(role=>[role,publicDer(keys[role])]))});
      const arbRaw=signed({...review,role:"ARB",reviewedUtc:at(-3000),arbSha256:null},keys.arb);
      const rqRaw=signed({...review,role:"RQ",reviewedUtc:at(-2000),arbSha256:sha(arbRaw)},
         mode==="invalid-review-signature"?keys.operator:keys.rq);
      const descriptor=enc({schema:"BKL046_BN_DEPLOYMENT_V1",scope,...actual,trustSha256:sha(trustRaw),
         arbSha256:sha(arbRaw),rqSha256:sha(rqRaw),validFromUtc:at(-4000),expiresUtc:at(30000)});
      const anchor={descriptorSha256:sha(descriptor),providerSha256:sha(providerCode)};
      if(mode==="provider-pin-wrong")anchor.providerSha256="0".repeat(64);
      if(mode==="descriptor-pin-wrong")anchor.descriptorSha256="0".repeat(64);
      const files={"provider.cjs":providerCode,"deployment.json":descriptor,"arb.json":arbRaw,
                   "rq.json":rqRaw,"trust.json":trustRaw};
      if(mode==="review-bytes-changed")files["rq.json"]=Buffer.concat([rqRaw,Buffer.from(" ")]);
      if(mode==="missing-trust")delete files["trust.json"];
      for(const [name,bytes] of Object.entries(files))await fs.writeFile(path.join(folder,name),bytes,{flag:"wx"});
      globalThis.fixture647={loaded:0,bound:0,queried:0,state:{
         operatorPrivate:(mode==="other-operator"?keys.peer:keys.operator).privateKey,
         async queryPeer(raw){
            globalThis.fixture647.queried++;
            const challenge=JSON.parse(raw);
            return signed({schema:"BKL046_BN_PEER_READY_V1",scope,challengeSha256:sha(raw),operation:challenge.operation,
               requestSha256:challenge.requestSha256,boot:challenge.boot,session:challenge.session,
               observedUtc:at(0),captureReady:true},keys.peer);
         }}};
      const open=()=>bindProviderSnapshot({folder,anchor,actual,verifyPublicDeployment,bindOperator,bindAuthority,now:()=>base});
      const rejected={"provider-pin-wrong":/PROVIDER_PIN_CHANGED/,"descriptor-pin-wrong":/DESCRIPTOR_PIN_CHANGED/,
         "review-bytes-changed":/DEPLOYMENT_RQ_CHANGED/,"invalid-review-signature":/SIGNATURE_INVALID/,
         "missing-trust":{code:"ENOENT"},"other-operator":/OPERATOR_SIGNER_CHANGED/}[mode];
      if(rejected) {
         assert.throws(open,rejected);
         const count=mode==="other-operator"?1:0;
         assert.equal(globalThis.fixture647.loaded,count);
         assert.equal(globalThis.fixture647.bound,count);
         assert.equal(globalThis.fixture647.queried,0);
         return {mode,refused:true,providerLoads:count,peerQueries:0};
      }
      const ingress=open();
      const request={schema:"BKL046_BN_RUN_REQUEST_V1",operation:"1".repeat(32),scope,planSha256:actual.planSha256,
         arbSha256:sha(arbRaw),rqSha256:sha(rqRaw),boot:actual.boot,session:actual.session,
         issuedUtc:at(-1000),expiresUtc:at(20000)};
      const data={...request,signature:crypto.sign(null,enc(request),keys.operator.privateKey).toString("base64")};
      const raw=enc(data);
      const ready=await ingress.verifyReviewsAndInteractivePeer(raw,data,sha(raw));
      assert.equal(ready.deploymentSha256,anchor.descriptorSha256);
      assert.equal(globalThis.fixture647.loaded,1);
      assert.equal(globalThis.fixture647.bound,1);
      assert.equal(globalThis.fixture647.queried,1);
      return {mode,refused:false,providerLoads:1,peerQueries:1};
   } finally {delete globalThis.fixture647;await fs.rm(folder,{recursive:true});}
}

(async()=>{
   const actual=measure({archive,launcher:path.join(__dirname,"launcher.cjs"),
      python:path.join(dependencies,"python","python.exe"),node:process.execPath,
      expectedNodeSha256:"b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484",
      expectedPythonSha256:"c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"});
   const active="K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json";
   const pre=sha(await fs.readFile(active));
   const scenarios=[];
   for(const name of ["success","provider-pin-wrong","descriptor-pin-wrong","review-bytes-changed",
      "invalid-review-signature","missing-trust","other-operator"])scenarios.push(await scenario(name,actual));
   const report=audit();
   assert.equal(report.anchorPresent,false);
   await assert.rejects(startReviewed(enc({operation:"1".repeat(32)})),
      /R4_RESERVATION_RETAINED.*BN_INSTALLED_DEPLOYMENT_ANCHOR_ABSENT/);
   assert.equal(sha(await fs.readFile(active)),pre);
   console.log(JSON.stringify({schema:"BKL046-BN-provider-load-order-v647",scenarios,
      canonicalStateSha256BeforeAfter:pre,canonicalPreflight:report,fixtureKeys:true,
      installRegistryWritten:false,admissionRequested:false,pixInsightStarted:false},null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
