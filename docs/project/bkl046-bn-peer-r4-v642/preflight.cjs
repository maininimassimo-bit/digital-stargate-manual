"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs/promises");
const path=require("node:path");

const enc=x=>Buffer.from(JSON.stringify(x));
const sha=x=>crypto.createHash("sha256").update(x).digest("hex");
const signed=(body,key)=>enc({body,signature:crypto.sign(null,enc(body),key.privateKey).toString("base64")});
const publicDer=key=>key.publicKey.export({format:"der",type:"spki"}).toString("base64");
const scope="BKL-046/BACKGROUND_NEUTRALIZATION/1719";
async function preflight({folder,authority,transport,boot,sessionText,witnessPidText}) {
   const transportRaw=await fs.readFile(transport);
   assert.equal(sha(transportRaw),"75dee48ae42f8c045606f37ae9f7c85b674866c3de3725fcf65ff2c2d8727863");
   const {query,randomPipe}=require(transport);
   assert.match(boot,/^[a-f0-9]{64}$/);
   const authorityRaw=await fs.readFile(authority);
   assert.equal(sha(authorityRaw),"d14d5c1cf045aa06c6f7a87c3fec323bcc3190b03a39494623b897976d5745c9");
   const {bindAuthority}=require(authority);
   const session=Number(sessionText),witnessPid=Number(witnessPidText);
   assert(Number.isSafeInteger(session)&&session>0&&Number.isSafeInteger(witnessPid)&&witnessPid>0);
   const planSha256="e590961d5efc3713ce0928a2a83e84e539fd512091dc3888aac868eb1a0f2b7e";
   const subject={scope,planSha256,matrixSha256:"eddda02d9a071707cc9da028b7fb3c52101e1c5587da615b98d69019cea10144",
      launcherSha256:planSha256};
   const roles=["arb","rq","operator"];
   const keys=Object.fromEntries(roles.map(role=>[role,crypto.generateKeyPairSync("ed25519")]));
   const review={schema:"BKL046_BN_REVIEW_V1",...subject,decision:"APPROVED"};
   const arbRaw=signed({...review,role:"ARB",reviewedUtc:new Date().toISOString(),arbSha256:null},keys.arb);
   const rqRaw=signed({...review,role:"RQ",reviewedUtc:new Date().toISOString(),arbSha256:sha(arbRaw)},keys.rq);
   const body={schema:"BKL046_BN_RUN_REQUEST_V1",operation:crypto.randomBytes(16).toString("hex"),
      scope,planSha256,arbSha256:sha(arbRaw),rqSha256:sha(rqRaw),boot,session,issuedUtc:new Date().toISOString(),
      expiresUtc:new Date(Date.now()+180000).toISOString()};
   const request={...body,signature:crypto.sign(null,enc(body),keys.operator.privateKey).toString("base64")};
   const raw=enc(request),requestSha256=sha(raw);
   const name=randomPipe();
   const expected={operation:body.operation,requestSha256,planSha256,boot,session};
   await fs.writeFile(path.join(folder,"enrollment.json"),enc({name,expected,witnessPid,operatorPublic:publicDer(keys.operator)}),{flag:"wx"});
   let peer;
   const until=Date.now()+150000;
   const peerPath=path.join(folder,"peer-public.json");
   while(!peer&&Date.now()<until) {
      try {peer=JSON.parse(await fs.readFile(peerPath,"utf8"));}
      catch(error) {
         if(error.code!=="ENOENT"&&!(error instanceof SyntaxError)) throw error;
         await new Promise(resolve=>setTimeout(resolve,200));
      }
   }
   assert(peer,"NO_INTERACTIVE_PEER_PUBLIC_KEY");
   const trust={schema:"BKL046_BN_AUTHORITY_V1",...subject,boot,session,
      keys:{...Object.fromEntries(roles.map(role=>[role,publicDer(keys[role])])),peer:peer.publicKey}};
   const trustRaw=enc(trust);
   const guard=bindAuthority({trustRaw,expectedTrustPin:sha(trustRaw),arbRaw,rqRaw,queryPeer:(challenge,signal)=>
      query(name,challenge,signal)});
   const ready=await guard.verifyReviewsAndInteractivePeer(raw,request,requestSha256);
   assert.equal(ready.operation,body.operation);
   await assert.rejects(guard.verifyReviewsAndInteractivePeer(raw,request,requestSha256),/REQUEST_ALREADY_USED/);
   await fs.writeFile(path.join(folder,"riscontro-richiesta.json"),JSON.stringify({
      ready:true,operation:ready.operation,requestSha256,challengeSha256:ready.challengeSha256,session,
      actualNamedPipe:true,ephemeralKeys:true,replayRefused:true,productionReviews:false,admissionRequested:false,
      pixInsightStarted:false},null,2)+ "\n",{flag:"wx"});
   const peerPublic=crypto.createPublicKey({type:"spki",format:"der",key:Buffer.from(peer.publicKey,"base64")});
   return {request,raw,ready,operator:keys.operator,peerPublic};
}

module.exports={preflight};
