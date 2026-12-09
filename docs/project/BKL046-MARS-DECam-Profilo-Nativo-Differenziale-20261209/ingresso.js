"use strict";

function decamProfileCanonical(value) {
   if (Array.isArray(value)) return "["+value.map(decamProfileCanonical).join(",")+"]";
   if (value && typeof value==="object")
      return "{"+Object.keys(value).sort().map(function(key){
         return JSON.stringify(key)+":"+decamProfileCanonical(value[key]);
      }).join(",")+"}";
   return JSON.stringify(value);
}

function prepareDifferentialProfile(plan, inputs, specification, directory, wire, fileIO, live, hashAscii) {
   var approved=specification.settings;
   var authority=Object.freeze({slot:221,reservation:plan.scope.reservation,descriptorSha256:plan.descriptorSha256});
   function need(value, reason) { if (!value) throw Error(reason); }
   function guard() { need(live()===true,"DECAM_DIFFERENTIAL_PROFILE_AUTHORITY"); }
   need(specification.slot===authority.slot && specification.reservation===authority.reservation &&
        specification.descriptorSha256===authority.descriptorSha256 && approved.gaiaDr3Sp.length===4 &&
        plan.gaiaPaths.length===4 && plan.gaiaPaths.every(function(p,i){
           return p.split("/").slice(-1)[0]===approved.gaiaDr3Sp[i].name;
        }) && hashAscii(decamProfileCanonical(approved))===specification.settingsSha256 &&
        hashAscii(decamProfileCanonical(approved.gaiaDr3Sp))===specification.configuredGaiaSha256 &&
        approved.consolePayloadRules.length===0 &&
        differentialArms.every(function(arm){
           var binding=inputs[arm].binding;
           return binding.catalogSha256===undefined && binding.filterExports===undefined &&
                  binding.configuredGaiaSha256===specification.configuredGaiaSha256 &&
                  binding.settingsSha256===specification.settingsSha256;
        }),"DECAM_DIFFERENTIAL_PROFILE_SPECIFICATION");
   guard();
   var channel=createDecamProfileClient(plan,specification,wire,live,hashAscii);
   var gaia=prepareGaiaForDecam({slot:authority.slot,descriptorSha256:authority.descriptorSha256,
                                gaiaPaths:plan.gaiaPaths},Gaia,function(scope){
      guard();
      return scope.slot===authority.slot && scope.descriptorSha256===authority.descriptorSha256;
   })();
   need(gaia.gaiaReadbackVerified===true,"DECAM_DIFFERENTIAL_PROFILE_GAIA");
   guard();
   var spectral=configureDecamWorkingXspd({
      slot:authority.slot,reservation:authority.reservation,directory:directory,
      fragment:directory+"decam-fragment.xspd",fragmentSha256:approved.spectralBinding.spectralFragmentSha256
   },fileIO,FilterManager,function(slot,reservation){
      guard();
      return slot===authority.slot && reservation===authority.reservation;
   },channel.authorizeBaseline,channel.approveExports);
   need(Object.keys(approved.spectralBinding).every(function(key){
           return spectral[key]===approved.spectralBinding[key];
        }),"DECAM_DIFFERENTIAL_PROFILE_SPECTRAL");
   need(channel.confirmProfile({
      settingsSha256:specification.settingsSha256,configuredGaiaSha256:specification.configuredGaiaSha256,
      baselineCatalogSha256:spectral.baselineCatalogSha256,readbackCatalogSha256:spectral.readbackCatalogSha256
   })===true,"DECAM_DIFFERENTIAL_PROFILE_CONFIRMATION");
   guard();
   var exports=Object.freeze({baselineCatalogSha256:spectral.baselineCatalogSha256,
                              readbackCatalogSha256:spectral.readbackCatalogSha256});
   var bound={};
   differentialArms.forEach(function(arm){
      var source=inputs[arm];
      bound[arm]=Object.freeze(Object.assign({},source,{
         binding:Object.freeze(Object.assign({},source.binding,{
            catalogSha256:exports.readbackCatalogSha256,filterExports:exports
         }))
      }));
   });
   return Object.freeze(bound);
}

function runDecamDifferentialEntry(frozen) {
   var fileIO=decamPjsrFileIO();
   var runtime=createDifferentialRuntime(frozen.plan,frozen.authority,frozen.directory,frozen.requestWaitMs,
      Object.assign({},fileIO,{now:function(){return Date.now();},sleep:function(ms){System.msleep(ms);}}));
   var first=Object.assign({},frozen.plan.scope,{field:"Orion",arm:"original",
      invocation:frozen.plan.stages.original.invocation});
   function live(){return runtime.assertAdmitted(first,1);}
   if (typeof frozen.endpoint!=="string" ||
       !/^\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}$/.test(frozen.endpoint))
      throw Error("DECAM_DIFFERENTIAL_PIPE_ENDPOINT");
   if (live()!==true) throw Error("DECAM_DIFFERENTIAL_ENTRY_ADMISSION");
   var wire=openDecamPjsrPipe(frozen.endpoint);
   try {
      var inputs=prepareDifferentialProfile(frozen.plan,frozen.inputs,frozen.profile,frozen.directory,
                                            wire,fileIO,live,runtime.requestIO.hashAscii);
      var operations=createDifferentialNativeOperations(frozen.plan,{
         directory:frozen.directory,inputs:inputs,fileIO:fileIO,
         assertAdmitted:runtime.assertAdmitted,assertConsoleExclusive:runtime.assertConsoleExclusive,
         utcNow:function(){return new Date().toISOString();},requestIO:runtime.requestIO,
         receipts:{sealDecamCalibration:sealDecamCalibration,sealDecamMgcEvidence:sealDecamMgcEvidence},
         createStageFiles:createDecamStageFiles
      });
      var bridge=bindDifferentialPipe(frozen.plan,wire,operations.hashAscii,runtime.assertAdmitted,
                                     differentialFrame,differentialPins);
      var wired=Object.assign({},operations,bridge,{
         spfcHooks:function(slot,n) {
            return Object.assign({},operations.spfcHooks(slot,n),{
               verifyFullProduct:function(product,custody) {
                  return bridge.verifySpfc(slot,n,product,custody,custody.byteLength);
               }
            });
         }
      });
      var producer=createDifferentialProducer(frozen.plan,wired);
      var results=[];
      for (var n=0;n<3;++n) {
         results.push(producer.advance());
         if (results[n]!=="MODEL_READ_BACK") break;
      }
      return results;
   } finally {
      wire.close();
   }
}

if (typeof module!=="undefined") module.exports={createDifferentialRuntime,runDecamDifferentialEntry};
