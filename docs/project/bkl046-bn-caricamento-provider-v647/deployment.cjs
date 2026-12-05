"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const shape=(value,keys,label)=>assert.deepEqual(Object.keys(value).sort(),[...keys].sort(),label);
const scope="BKL-046/BACKGROUND_NEUTRALIZATION/1719";
const policy=["host","boot","session","planSha256","matrixSha256","launcherSha256","nodeSha256",
              "pythonSha256","pixInsightSha256","observerSha256"];
const validPin=value=>typeof value==="string"&&/^[a-f0-9]{64}$/.test(value);

function object(raw,limit=8192) {
   assert(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=limit,"BN_DEPLOYMENT_BYTES");
   const value=JSON.parse(raw);
   assert(value!==null&&typeof value==="object"&&!Array.isArray(value),"BN_DEPLOYMENT_OBJECT");
   assert(Buffer.from(JSON.stringify(value)).equals(raw),"BN_DEPLOYMENT_NONCANONICAL");
   return value;
}
function exactPin(raw,pin,label) {
   assert(validPin(pin)&&Buffer.isBuffer(raw)&&hash(raw)===pin,label);
}
function when(stamp) {
   assert.equal(typeof stamp,"string");
   const millis=Date.parse(stamp);
   assert(Number.isSafeInteger(millis)&&new Date(millis).toISOString()===stamp,"BN_DEPLOYMENT_UTC_REQUIRED");
   return millis;
}
function key(raw) {
   assert.equal(typeof raw,"string");
   const der=Buffer.from(raw,"base64");
   assert.equal(der.toString("base64"),raw,"BN_DEPLOYMENT_KEY_ENCODING");
   const pub=crypto.createPublicKey({type:"spki",format:"der",key:der});
   assert.equal(pub.asymmetricKeyType,"ed25519","BN_DEPLOYMENT_KEY_TYPE");
   return pub;
}

function verifyPublicDeployment({descriptorRaw,expectedDescriptorSha256,trustRaw,arbRaw,rqRaw,
   actual,queryPeer,bindAuthority,now=Date.now}) {
   // expectedDescriptorSha256 comes from the authenticated deployment channel.
   // The descriptor, reviews and trust are public; the signer is an opaque KeyObject.
   exactPin(descriptorRaw,expectedDescriptorSha256,"BN_DEPLOYMENT_ANCHOR_CHANGED");
   const descriptor=object(descriptorRaw);
   shape(descriptor,["schema","scope",...policy,"trustSha256","arbSha256","rqSha256","validFromUtc","expiresUtc"],
         "BN_DEPLOYMENT_SHAPE");
   assert.equal(descriptor.schema,"BKL046_BN_DEPLOYMENT_V1","BN_DEPLOYMENT_SCHEMA");
   assert.equal(descriptor.scope,scope,"BN_DEPLOYMENT_WRONG_SCOPE");
   assert.equal(descriptor.host,"DSG-SHARED");
   assert(Number.isSafeInteger(descriptor.session)&&descriptor.session>0,"BN_DEPLOYMENT_SESSION");
   for(const name of policy) {
      if(name!=="host"&&name!=="session") assert(validPin(descriptor[name]),"BN_DEPLOYMENT_INVALID_PIN:"+name);
      assert.equal(descriptor[name],actual[name],"BN_DEPLOYMENT_RUNTIME_CHANGED:"+name);
   }
   const starts=when(descriptor.validFromUtc),expires=when(descriptor.expiresUtc);
   assert(starts<expires&&expires-starts<=24*60*60*1000,"BN_DEPLOYMENT_TTL");
   const active=()=>{
      const instant=now();
      assert(starts<=instant&&instant<expires,"BN_DEPLOYMENT_EXPIRED_OR_NOT_STARTED");
   };
   active();
   exactPin(trustRaw,descriptor.trustSha256,"BN_DEPLOYMENT_TRUST_CHANGED");
   exactPin(arbRaw,descriptor.arbSha256,"BN_DEPLOYMENT_ARB_CHANGED");
   exactPin(rqRaw,descriptor.rqSha256,"BN_DEPLOYMENT_RQ_CHANGED");
   const trust=object(trustRaw);
   for(const field of ["scope","boot","session","planSha256","matrixSha256","launcherSha256"])
      assert.equal(trust[field],descriptor[field],"BN_DEPLOYMENT_TRUST_SCOPE:"+field);

   const operatorPublic=key(trust.keys.operator),peerPublic=key(trust.keys.peer);
   const authority=bindAuthority({trustRaw,expectedTrustPin:descriptor.trustSha256,arbRaw,rqRaw,queryPeer,now});
   return {descriptor,operatorPublic,peerPublic,authority,active,expires,expectedDescriptorSha256};
}

function bindOperator(validation,operatorPrivate) {
   const {descriptor,operatorPublic,peerPublic,authority,active,expires,expectedDescriptorSha256}=validation;
   assert.equal(operatorPrivate.type,"private","BN_OPERATOR_SIGNER_REQUIRED");
   const publicFromSigner=crypto.createPublicKey(operatorPrivate).export({format:"der",type:"spki"});
   assert(publicFromSigner.equals(operatorPublic.export({format:"der",type:"spki"})),
      "BN_DEPLOYMENT_OPERATOR_SIGNER_CHANGED");
   active();
   let entered=false;
   return Object.freeze({
      descriptorSha256:expectedDescriptorSha256, operatorPrivate,operatorPublic,peerPublic,boot:descriptor.boot,
      async verifyReviewsAndInteractivePeer(raw,data,pin) {
         assert(!entered,"BN_DEPLOYMENT_REQUEST_ALREADY_ATTEMPTED");
         active();
         assert(when(object(raw).expiresUtc)<=expires,"BN_REQUEST_OUTLIVES_DEPLOYMENT");
         entered=true;
         const ready=await authority.verifyReviewsAndInteractivePeer(raw,data,pin);
         active();
         return {...ready,deploymentSha256:expectedDescriptorSha256};
      }
   });
}

function bindDeployment(options) {
   return bindOperator(verifyPublicDeployment(options),options.operatorPrivate);
}

module.exports={bindDeployment,verifyPublicDeployment,bindOperator};
