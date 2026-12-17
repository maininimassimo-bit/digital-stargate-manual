"use strict";

function createDifferentialRuntime(plan, authority, directory, requestWaitMs, io) {
   var r4="K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/";
   var current="K:/DigitalStarGate/pixinsight-coordination-20261114-r1/CURRENT.json";
   var arms=["original","gradientOnly","gradientAndSources"];
   var digest=/^[0-9a-f]{64}$/;
   var uuid=/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
   var base=Object.freeze(Object.assign({},plan.scope));
   var fence=Object.freeze(Object.assign({},authority));
   var consoleClaims=new Set();
   function need(value,error) {
      if (!value) throw Error(error);
   }
   function pid(value) {
      return Number.isSafeInteger(value) && value>0;
   }
   need(base.operation==="BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001" &&
        typeof base.reservation==="string" && uuid.test(base.reservation) && pid(base.session) &&
        base.reservation===fence.reservation && base.operation===fence.operation &&
        base.session===fence.session && pid(fence.guardianPid) && pid(fence.parentPid) && pid(fence.callerPid) &&
        new Set([fence.guardianPid,fence.parentPid,fence.callerPid]).size===3 &&
        typeof fence.parentFiletime==="string" && /^[1-9][0-9]{0,19}$/.test(fence.parentFiletime) &&
        typeof fence.activeSha256==="string" && digest.test(fence.activeSha256) &&
        typeof fence.originalSha256==="string" && digest.test(fence.originalSha256) &&
        typeof fence.currentSha256==="string" && digest.test(fence.currentSha256) &&
        typeof plan.descriptorSha256==="string" && digest.test(plan.descriptorSha256) &&
        fence.descriptorSha256===plan.descriptorSha256 &&
        typeof directory==="string" && /^O:\/(?:[^/\\:*?"<>|]+\/)+$/.test(directory) &&
        directory.split("/").slice(-2,-1)[0]===base.reservation &&
        !directory.split("/").some(function(a){return a==="." || a==="..";}) &&
        Number.isSafeInteger(requestWaitMs) && requestWaitMs>0 && requestWaitMs<=30000,
        "DECAM_ENTRY_RUNTIME_SCOPE");
   function readBound(path,max) {
      var size=io.size(path);
      need(Number.isSafeInteger(size) && size>0 && size<=max,"DECAM_ENTRY_RUNTIME_FILE_SIZE");
      var data=io.read(path);
      need(data && data.length===size && io.size(path)===size,"DECAM_ENTRY_RUNTIME_FILE_CHANGED");
      return {text:data.toString(),sha256:io.hashBytes(data)};
   }
   function validateRecords() {
      var prefix=r4+base.reservation;
      need(!io.exists(prefix+"-released.json"),"DECAM_ENTRY_RUNTIME_RELEASED");
      need(readBound(current,65536).sha256===fence.currentSha256,"DECAM_ENTRY_RUNTIME_CURRENT_PIN");
      var active=readBound(r4+"active.json",8192);
      var acquired=readBound(prefix+"-acquired.json",8192);
      var original=readBound(prefix+"-original.json",8192);
      need(active.sha256===fence.activeSha256 && acquired.sha256===active.sha256 &&
           original.sha256===fence.originalSha256,"DECAM_ENTRY_RUNTIME_RECORD_PIN");
      var a=JSON.parse(active.text), o=JSON.parse(original.text);
      // R4 persists FILETIME as a JSON integer that can exceed JavaScript safe precision.
      var filetimes=original.text.match(/"creationFiletime"\s*:\s*[1-9][0-9]{0,19}(?=\s*[,}])/g);
      var exactFiletime=filetimes && filetimes.length===1 ? filetimes[0].split(":")[1].trim():null;
      need(a.protocol==="DSG_PI_SERIAL_V1" && a.milestone==="BKL-046" &&
           a.reservation===base.reservation && a.operation===base.operation &&
           a.coordinatorPid===fence.guardianPid && o.pid===fence.parentPid &&
           exactFiletime===fence.parentFiletime && o.callerPid===fence.callerPid,
           "DECAM_ENTRY_RUNTIME_RECORD_SCOPE");
      need(readBound(r4+"active.json",8192).sha256===active.sha256 &&
           readBound(current,65536).sha256===fence.currentSha256 &&
           !io.exists(prefix+"-released.json"),"DECAM_ENTRY_RUNTIME_RECORD_DRIFT");
      return true;
   }
   function isStage(slot,n) {
      var arm=arms[n-1];
      return slot && arm!==undefined && slot.field==="Orion" && slot.arm===arm &&
         slot.invocation===plan.stages[arm].invocation &&
         Object.keys(base).every(function(key){return slot[key]===base[key];});
   }
   function assertAdmitted(slot,n) {
      return isStage(slot,n) && validateRecords();
   }
   function readRequest(n,limit) {
      need(Number.isSafeInteger(n) && n>=1 && n<=arms.length && limit===65536,"DECAM_ENTRY_RUNTIME_REQUEST_SCOPE");
      var filename=directory+"stage-"+n+"-request.json";
      var deadline=io.now()+requestWaitMs;
      // The parent publishes its request after launching the original process.
      while (true) {
         validateRecords();
         var remaining=deadline-io.now();
         if(remaining<=0) throw Error("DECAM_ENTRY_RUNTIME_REQUEST_DEADLINE");
         if (io.exists(filename)) return readBound(filename,limit);
         io.sleep(Math.min(25,remaining));
      }
   }
   return {assertAdmitted:assertAdmitted,
           assertConsoleExclusive:function(slot,n){
              if (!assertAdmitted(slot,n) || consoleClaims.has(n)) return false;
              consoleClaims.add(n);
              return true;
           },
           requestIO:{readRequest:readRequest,hashAscii:function(text){return io.hashBytes(io.utf8(text));}}};
}

function runDecamDifferentialEntry(frozen) {
   var fileIO=decamPjsrFileIO();
   var runtime=createDifferentialRuntime(frozen.plan,frozen.authority,frozen.directory,frozen.requestWaitMs,
      Object.assign({},fileIO,{now:function(){return Date.now();},sleep:function(ms){System.msleep(ms);}}));
   var operations=createDifferentialNativeOperations(frozen.plan,{
      directory:frozen.directory,inputs:frozen.inputs,fileIO:fileIO,
      assertAdmitted:runtime.assertAdmitted,assertConsoleExclusive:runtime.assertConsoleExclusive,
      utcNow:function(){return new Date().toISOString();},requestIO:runtime.requestIO,
      receipts:{sealDecamCalibration:sealDecamCalibration,sealDecamMgcEvidence:sealDecamMgcEvidence},
      createStageFiles:createDecamStageFiles
   });
   if (typeof frozen.endpoint!=="string" ||
       !/^\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}$/.test(frozen.endpoint))
      throw Error("DECAM_DIFFERENTIAL_PIPE_ENDPOINT");
   var first=Object.assign({},frozen.plan.scope,{field:"Orion",arm:"original",
      invocation:frozen.plan.stages.original.invocation});
   if (runtime.assertAdmitted(first,1)!==true) throw Error("DECAM_DIFFERENTIAL_ENTRY_ADMISSION");
   var wire=openDecamPjsrPipe(frozen.endpoint);
   try {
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
