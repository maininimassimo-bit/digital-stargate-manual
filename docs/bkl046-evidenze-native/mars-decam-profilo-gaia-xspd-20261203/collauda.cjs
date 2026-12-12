"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {bindDecamScientificProfile}=require("./componi-profilo.js");
const hash=text=>crypto.createHash("sha256").update(text).digest("hex");
const raw=fs.readFileSync(path.join(__dirname,"settings-candidata.json"));
const result=JSON.parse(fs.readFileSync(path.join(__dirname,"riscontro.json")));
const reservation="a876f9f3-37ee-4ac5-ac33-375aeba58942";
const settings=JSON.parse(raw);
assert.equal(hash(raw),result.settingsSha256);
const specification={...result,settings,reservation};
const plan={gaiaPaths:result.gaiaPaths,descriptorSha256:result.descriptorSha256,scope:{reservation}};
const inputs={Orion:{binding:{}},M20:{binding:{}}};
const cases=[];
for(const [mode,error] of [["valid",null],["wrongGaia",/GAIA/],["wrongCurve",/SPECTRAL/],
                            ["lost",/AUTHORITY/],["no-confirmation",/CONFIRMATION/],["wrong-roster",/BINDING/],["changed-settings",/BINDING/]]){
   const steps=[];
   const services={
      hashAscii:hash,assertProfile(){return mode!=="lost" || !steps.length;},
      configureGaia(config,guard){
         assert(guard(config));steps.push("GAIA");
         return {...config,gaiaReadbackVerified:mode!=="wrongGaia"};
      },
      configureXspd(guard){
         assert(guard(221,reservation));steps.push("XSPD");
         return {...settings.spectralBinding,baselineCatalogSha256:"a".repeat(64),readbackCatalogSha256:"b".repeat(64),
                 grayFilterName:mode==="wrongCurve"?"other":settings.spectralBinding.grayFilterName};
      },
      confirmProfile(packet){
         assert.equal(packet.settingsSha256,result.settingsSha256);
         assert.equal(packet.configuredGaiaSha256,result.configuredGaiaSha256);
         steps.push("CONFIRM");return mode!=="no-confirmation";
      }
   };
   const candidate={...plan,gaiaPaths:mode==="wrong-roster"?plan.gaiaPaths.slice().reverse():plan.gaiaPaths};
   const run=()=>bindDecamScientificProfile(candidate,inputs,{...specification,settingsSha256:mode==="changed-settings"?"0".repeat(64):specification.settingsSha256},services);
   if(error)assert.throws(run,error);
   else{
      const data=run();
      assert.equal(data.Orion.binding.settingsSha256,result.settingsSha256);
      assert.deepEqual(data.Orion.binding,data.M20.binding);
      assert.deepEqual(steps,["GAIA","XSPD","CONFIRM"]);
   }
   assert.deepEqual(inputs,{Orion:{binding:{}},M20:{binding:{}}});
   cases.push({case:mode,steps});
}
console.log(JSON.stringify({cases,realSettingsDigestVerified:true,gaiaAndXspdSimulated:true,
   canonicalAdmissionRequested:false,pixInsightStarted:false}));