"use strict";

const DECamDigest=/^[0-9a-f]{64}$/;
function decamCheck(value,error) {
   if (!value) throw Error(error);
}
function decamOrdinal(value) {
   return Number.isSafeInteger(value) && value>=0;
}
function decamSamePin(a,b) {
   return !!a && !!b && a.sha256===b.sha256 && a.byteLength===b.byteLength;
}

function sealDecamCalibration(scope, binding, spfc, files) {
   decamCheck(spfc.executeGlobal===true && spfc.isValid===true &&
              decamOrdinal(spfc.startOrdinal) && decamOrdinal(spfc.endOrdinal) &&
              decamOrdinal(spfc.xisfReadback.endOrdinal) &&
              spfc.startOrdinal<spfc.endOrdinal && spfc.endOrdinal<spfc.xisfReadback.endOrdinal,
              "DECAM_EVIDENCE_SPFC_STATUS");
   decamCheck(["inputSha256","settingsSha256","catalogSha256","pixInsightSha256","configuredGaiaSha256"]
              .every(function(key){return typeof binding[key]==="string" && DECamDigest.test(binding[key]);}) &&
              ["baselineCatalogSha256","readbackCatalogSha256"].every(function(key){
                 return typeof binding.filterExports[key]==="string" && DECamDigest.test(binding.filterExports[key]);
              }),"DECAM_EVIDENCE_SCOPE_PIN");
   var proof=spfc.formatReadback;
   decamCheck(proof.field===scope.field && proof.inputFitsSha256===binding.inputSha256 &&
              typeof proof.xisfSha256==="string" && DECamDigest.test(proof.xisfSha256),
              "DECAM_EVIDENCE_FORMAT_PIN");
   var output=files.pinOutput("calibratedImage",proof.xisfSha256);
   var calibratedScope=Object.freeze(Object.assign({},scope,{
      inputSha256:binding.inputSha256,settingsSha256:binding.settingsSha256,
      catalogSha256:binding.catalogSha256,pixInsightSha256:binding.pixInsightSha256,
      calibratedImageSha256:output.sha256
   }));
   var receipt={
      scope:calibratedScope,executeGlobal:true,isValid:true,startOrdinal:spfc.startOrdinal,
      endOrdinal:spfc.endOrdinal,processSettings:spfc.processSettings,properties:spfc.properties,
      filterExports:binding.filterExports,configuredGaiaSha256:binding.configuredGaiaSha256,
      xisfReadback:{scope:calibratedScope,endOrdinal:spfc.xisfReadback.endOrdinal,
                    sha256:output.sha256,properties:spfc.xisfReadback.properties}
   };
   var receiptPin=files.writeCalibration(receipt);
   return Object.freeze({path:files.path("calibratedImage"),xisfSha256:output.sha256,
             formatReadback:proof,scope:calibratedScope,receiptPin:receiptPin,outputPin:output,
             readbackOrdinal:spfc.xisfReadback.endOrdinal});
}

function sealDecamMgcEvidence(scope, ready, mgc, files, time) {
   decamCheck(mgc.scope && Object.keys(scope).every(function(key){return mgc.scope[key]===scope[key];}),
              "DECAM_EVIDENCE_MGC_SCOPE");
   decamCheck(mgc.nativeStatus && typeof mgc.nativeStatus.executeGlobal==="boolean" &&
              typeof mgc.nativeStatus.isValid==="boolean" && decamOrdinal(mgc.startOrdinal) &&
              decamOrdinal(mgc.endOrdinal) && ready.readbackOrdinal<mgc.startOrdinal && mgc.startOrdinal<mgc.endOrdinal,
              "DECAM_EVIDENCE_MGC_STATUS");
   var valid=mgc.nativeStatus.executeGlobal && mgc.nativeStatus.isValid;
   var model=mgc.outcome==="MODEL_READ_BACK";
   decamCheck((model && valid && mgc.model && mgc.model.readWithoutNormalization===true &&
               decamOrdinal(mgc.model.endOrdinal) && mgc.endOrdinal<mgc.model.endOrdinal) ||
              (!model && !valid && mgc.model===null && mgc.outcome==="NATIVE_CAUSE_UNPROVEN"),
              "DECAM_EVIDENCE_MGC_OUTCOME");
   var start=Date.parse(time.startUtc), end=Date.parse(time.endUtc);
   decamCheck(typeof time.startUtc==="string" && typeof time.endUtc==="string" &&
              /Z$/.test(time.startUtc) && /Z$/.test(time.endUtc) &&
              Number.isFinite(start) && Number.isFinite(end) && start<=end,"DECAM_EVIDENCE_TIME");
   var artifacts=files.pins(model);
   decamCheck(decamSamePin(ready.receiptPin,artifacts.calibration) &&
              decamSamePin(ready.outputPin,artifacts.calibratedImage) &&
              decamSamePin(mgc.console,artifacts.console) &&
              (!model || decamSamePin(mgc.model.pin,artifacts.model)),
              "DECAM_EVIDENCE_ARTIFACT_BINDING");
   var finalScope=Object.freeze(Object.assign({},ready.scope,{spfcReceiptSha256:artifacts.calibration.sha256}));
   var record={scope:finalScope,startOrdinal:mgc.startOrdinal,endOrdinal:mgc.endOrdinal,
               executeGlobal:mgc.nativeStatus.executeGlobal,isValid:mgc.nativeStatus.isValid,
               consoleSha256:artifacts.console.sha256,terminalDiagnostic:null};
   if (model) record.modelSha256=artifacts.model.sha256;
   var readback=model?{scope:finalScope,modelSha256:artifacts.model.sha256,
                       readWithoutNormalization:true,endOrdinal:mgc.model.endOrdinal}:null;
   return {artifacts:artifacts,evidence:{record:record,modelReadback:readback,startUtc:time.startUtc,endUtc:time.endUtc,
           nativeOutcome:mgc.outcome,formatReadback:ready.formatReadback}};
}

if (typeof module!=="undefined") module.exports={sealDecamCalibration,sealDecamMgcEvidence};