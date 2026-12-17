"use strict";

function bindDecamScientificProfile(plan, inputs, specification, services) {
   var hex=/^[0-9a-f]{64}$/;
   var snapshot=plan.scope;
   var approved=specification.settings;
   var gaiaPaths=plan.gaiaPaths.slice();
   function check(value,error){if(!value)throw Error(error);}
   function canonical(value){
      if (Array.isArray(value)) return "["+value.map(canonical).join(",")+"]";
      if (value && typeof value==="object")
         return "{"+Object.keys(value).sort().map(function(key){return JSON.stringify(key)+":"+canonical(value[key]);}).join(",")+"}";
      return JSON.stringify(value);
   }
   function ready() {
      check(services.assertProfile(specification.slot,snapshot.reservation,plan.descriptorSha256)===true,
            "DECAM_PROFILE_AUTHORITY");
   }
   check(specification.slot===221 && snapshot.reservation===specification.reservation &&
         plan.descriptorSha256===specification.descriptorSha256 && gaiaPaths.length===4 &&
         approved.gaiaDr3Sp.length===gaiaPaths.length &&
         gaiaPaths.every(function(p,i){return p.split("/").slice(-1)[0]===approved.gaiaDr3Sp[i].name;}) &&
         hex.test(specification.settingsSha256) && hex.test(specification.configuredGaiaSha256) &&
         services.hashAscii(canonical(approved))===specification.settingsSha256 &&
         services.hashAscii(canonical(approved.gaiaDr3Sp))===specification.configuredGaiaSha256 &&
         approved.consolePayloadRules.length===0,"DECAM_PROFILE_BINDING");
   ready();
   var gaia=services.configureGaia({slot:221,descriptorSha256:plan.descriptorSha256,gaiaPaths:gaiaPaths},
      function(scope){
         ready();
         return scope.slot===221 && scope.descriptorSha256===plan.descriptorSha256;
      });
   check(gaia && gaia.gaiaReadbackVerified===true && gaia.slot===221 &&
         gaia.descriptorSha256===plan.descriptorSha256,"DECAM_PROFILE_GAIA");
   ready();
   var spectral=services.configureXspd(function(slot,reservation){
      ready();
      return slot===221 && reservation===snapshot.reservation;
   });
   check(spectral && Object.keys(approved.spectralBinding).every(function(key){
      return spectral[key]===approved.spectralBinding[key];
   }) && typeof spectral.baselineCatalogSha256==="string" && hex.test(spectral.baselineCatalogSha256) &&
      typeof spectral.readbackCatalogSha256==="string" && hex.test(spectral.readbackCatalogSha256),
      "DECAM_PROFILE_SPECTRAL");
   ready();
   var approval=services.confirmProfile({
      scope:snapshot,settingsSha256:specification.settingsSha256,configuredGaiaSha256:specification.configuredGaiaSha256,
      baselineCatalogSha256:spectral.baselineCatalogSha256,readbackCatalogSha256:spectral.readbackCatalogSha256
   });
   check(approval===true,"DECAM_PROFILE_CONFIRMATION");
   ready();
   var result={};
   ["Orion","M20"].forEach(function(field){
      var current=inputs[field];
      result[field]=Object.freeze(Object.assign({},current,{
         binding:Object.freeze(Object.assign({},current.binding,{
            settingsSha256:specification.settingsSha256,configuredGaiaSha256:specification.configuredGaiaSha256,
            filterExports:Object.freeze({baselineCatalogSha256:spectral.baselineCatalogSha256,
                                         readbackCatalogSha256:spectral.readbackCatalogSha256})
         }))
      }));
   });
   return Object.freeze(result);
}
if (typeof module!=="undefined") module.exports={bindDecamScientificProfile};