"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {isBuiltin}=require("node:module");
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const HEX=/^[a-f0-9]{64}$/;

function readLocal(root,name,maxBytes) {
   const file=path.join(root,name),info=fs.lstatSync(file);
   assert(info.isFile()&&!info.isSymbolicLink()&&info.size>0&&info.size<=maxBytes,"BN_PROVIDER_FILE_TYPE_OR_SIZE");
   const raw=fs.readFileSync(file);
   assert.equal(raw.length,info.size,"BN_PROVIDER_FILE_CHANGED");
   return raw;
}

function bindProviderSnapshot({folder,anchor,actual,verifyPublicDeployment,bindOperator,bindAuthority,now=Date.now}) {
   assert.match(anchor.descriptorSha256,HEX,"BN_PROVIDER_DESCRIPTOR_ANCHOR_FORMAT");
   assert.match(anchor.providerSha256,HEX,"BN_PROVIDER_CODE_ANCHOR_FORMAT");
   const descriptorRaw=readLocal(folder,"deployment.json",8192);
   assert.equal(sha(descriptorRaw),anchor.descriptorSha256,"BN_INSTALLED_DESCRIPTOR_PIN_CHANGED");
   const provider=readLocal(folder,"provider.cjs",256<<10);
   assert.equal(sha(provider),anchor.providerSha256,"BN_INSTALLED_PROVIDER_PIN_CHANGED");
   const trustRaw=readLocal(folder,"trust.json",8192);
   const arbRaw=readLocal(folder,"arb.json",8192);
   const rqRaw=readLocal(folder,"rq.json",8192);
   let providerQuery;
   // This validator checks both reviews before executing any provider code.
   const publicSet=verifyPublicDeployment({descriptorRaw,expectedDescriptorSha256:anchor.descriptorSha256,
      trustRaw,arbRaw,rqRaw,actual,bindAuthority,now,
      queryPeer:(raw,signal)=>{
         assert(typeof providerQuery==="function","BN_PEER_PROVIDER_NOT_BOUND");
         return providerQuery(raw,signal);
      }});
   const exported={exports:{}};
   new Function("module","require",provider.toString("utf8"))(exported,name=>{
      assert(isBuiltin(name),"BN_PROVIDER_NONBUILTIN_REQUIRE");
      return require(name);
   });
   assert.equal(typeof exported.exports.bindProvider,"function","BN_PROVIDER_ENTRY_REQUIRED");
   const state=exported.exports.bindProvider({runtime:actual,descriptorSha256:anchor.descriptorSha256});
   assert.equal(typeof state.queryPeer,"function","BN_PEER_PROVIDER_NOT_BOUND");
   providerQuery=state.queryPeer;
   return bindOperator(publicSet,state.operatorPrivate);
}
module.exports={bindProviderSnapshot};
