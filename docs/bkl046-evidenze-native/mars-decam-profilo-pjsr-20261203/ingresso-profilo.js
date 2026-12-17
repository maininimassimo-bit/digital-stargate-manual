"use strict";

function createDecamProfileClient(plan, specification, wire, validate, hashAscii) {
   var base=Object.freeze(Object.assign({},plan.scope,{nonce:plan.nonce,slot:221,
                                                       descriptorSha256:plan.descriptorSha256}));
   var phase=0, baselineSha256=null, exports=null;
   function canonical(value) {
      if (Array.isArray(value)) return "["+value.map(canonical).join(",")+"]";
      if (value && typeof value==="object")
         return "{"+Object.keys(value).sort().map(function(key){
            return JSON.stringify(key)+":"+canonical(value[key]);
         }).join(",")+"}";
      return JSON.stringify(value);
   }
   function ref(value) {
      if (!value || !Number.isSafeInteger(value.byteLength) || value.byteLength<=0 ||
          value.byteLength>1024*1024 || typeof value.sha256!=="string" || !/^[0-9a-f]{64}$/.test(value.sha256))
         throw Error("DECAM_PROFILE_CLIENT_FILE_PIN");
      return {byteLength:value.byteLength,sha256:value.sha256};
   }
   function exchange(expectedPhase,schema,details) {
      if (phase!==expectedPhase || validate()!==true)
         throw Error("DECAM_PROFILE_CLIENT_ORDER");
      phase=-1;
      var frame=canonical(Object.assign({},base,details,{schema:schema}));
      wire.send(frame);
      var raw=wire.receiveAcceptance();
      var reply=JSON.parse(raw);
      if (Object.keys(reply).sort().join(",")!=="proof,requestSha256" ||
          reply.requestSha256!==hashAscii(frame) || raw!==canonical(reply) || validate()!==true)
         throw Error("DECAM_PROFILE_CLIENT_ACK");
      phase=expectedPhase+1;
      return reply.proof;
   }
   return {
      authorizeBaseline:function(before,fragment) {
         var confirmed=exchange(0,"BKL046_DECAM_PROFILE_BEFORE_V1",{
            before:ref(before),fragment:ref(fragment),configuredGaiaSha256:specification.configuredGaiaSha256
         })===true;
         if(confirmed)baselineSha256=before.sha256;
         return confirmed;
      },
      approveExports:function(before,after,fragment){
         if(before.sha256!==baselineSha256 ||
            fragment.sha256!==specification.settings.spectralBinding.spectralFragmentSha256)
            throw Error("DECAM_PROFILE_CLIENT_EXPORT_REFERENCE");
         exports=exchange(1,"BKL046_DECAM_PROFILE_AFTER_V1",{after:ref(after),baselineCatalogSha256:baselineSha256});
         return exports;
      },
      confirmProfile:function(proof){
         if (!exports || proof.settingsSha256!==specification.settingsSha256 ||
             proof.configuredGaiaSha256!==specification.configuredGaiaSha256 ||
             proof.baselineCatalogSha256!==baselineSha256 ||
             proof.readbackCatalogSha256!==exports.readbackCatalogSha256)
            throw Error("DECAM_PROFILE_CLIENT_CONFIRMATION_REFERENCE");
         return exchange(2,"BKL046_DECAM_PROFILE_CONFIRM_V1",{
            settingsSha256:proof.settingsSha256,configuredGaiaSha256:proof.configuredGaiaSha256,
            baselineCatalogSha256:proof.baselineCatalogSha256,readbackCatalogSha256:proof.readbackCatalogSha256
         })===true;
      }
   };
}

function runDecamPjsrEntry(frozen) {
   var fileIO=decamPjsrFileIO();
   var runtime=createDecamRuntime(frozen.plan,frozen.authority,frozen.directory,frozen.requestWaitMs,
      Object.assign({},fileIO,{now:function(){return Date.now();},sleep:function(ms){System.msleep(ms);}}));
   var first=Object.assign({},frozen.plan.scope,{field:"Orion",invocation:frozen.plan.fields.Orion.invocation});
   function live(){return runtime.assertAdmitted(first,1);}
   if (live()!==true)throw Error("DECAM_PROFILE_CLIENT_ORDER");
   var wire=openDecamPjsrPipe(frozen.endpoint);
   try {
      var service=createDecamProfileClient(frozen.plan,frozen.profile,wire,live,runtime.requestIO.hashAscii);
      var inputs=bindDecamScientificProfile(frozen.plan,frozen.inputs,frozen.profile,{
         hashAscii:runtime.requestIO.hashAscii,
         assertProfile:function(slot,reservation,descriptor){
            return slot===221 && reservation===first.reservation && descriptor===frozen.plan.descriptorSha256 && live();
         },
         configureGaia:function(configuration,guard){return prepareGaiaForDecam(configuration,Gaia,guard)();},
         configureXspd:function(guard){
            return configureDecamWorkingXspd({slot:221,reservation:first.reservation,directory:frozen.directory,
                   fragment:frozen.directory+"decam-fragment.xspd",
                   fragmentSha256:frozen.profile.settings.spectralBinding.spectralFragmentSha256},
                   fileIO,FilterManager,guard,service.authorizeBaseline,service.approveExports);
         },
         confirmProfile:service.confirmProfile
      });
      var operations=createDecamNativeOperations(frozen.plan,{
         directory:frozen.directory,inputs:inputs,fileIO:fileIO,
         assertAdmitted:runtime.assertAdmitted,assertConsoleExclusive:runtime.assertConsoleExclusive,
         utcNow:function(){return new Date().toISOString();},requestIO:runtime.requestIO,
         receipts:{sealDecamCalibration:sealDecamCalibration,sealDecamMgcEvidence:sealDecamMgcEvidence},
         createStageFiles:createDecamStageFiles
      });
      return runDecamPjsrStages(frozen.plan,operations,frozen.endpoint,wire);
   } finally {
      wire.close();
   }
}

if (typeof module!=="undefined") module.exports={createDecamProfileClient,runDecamPjsrEntry};