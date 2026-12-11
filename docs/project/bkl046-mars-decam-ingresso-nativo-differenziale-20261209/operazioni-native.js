"use strict";

function createDifferentialNativeOperations(plan, environment) {
   var arms=["original","gradientOnly","gradientAndSources"];
   var stages=new Map(), ordinal=0;
   var io=environment.fileIO;
   var admitted=environment.assertAdmitted;
   var clock=environment.utcNow;
   var requestIO=environment.requestIO;
   var seals=environment.receipts;
   function need(value,error) {
      if (!value) throw Error(error);
   }
   function scopeIs(actual,wanted) {
      return actual && Object.keys(wanted).every(function(key){return actual[key]===wanted[key];});
   }
   function guard(state) {
      need(admitted(state.scope,state.sequence)===true,"DECAM_NATIVE_HOOK_ADMISSION");
   }
   function pinsEqual(p,q) {
      return p.sha256===q.sha256 && p.byteLength===q.byteLength;
   }
   function inspect(path,limit) {
      var size=io.size(path);
      need(Number.isSafeInteger(size) && size>0 && size<=limit,"DECAM_NATIVE_HOOK_FILE_SIZE");
      var bytes=io.read(path);
      need(bytes && bytes.length===size && io.size(path)===size,"DECAM_NATIVE_HOOK_FILE_CHANGED");
      return {sha256:io.hashBytes(bytes),byteLength:size};
   }
   function expectOutput(state,kind,path) {
      guard(state);
      need(path===state.files.path(kind),"DECAM_NATIVE_HOOK_OUTPUT_PATH");
   }
   function mark(state,name) {
      guard(state);
      ++ordinal;
      if(name==="MGC_START") state.startUtc=clock();
      if(name==="MGC_END") state.endUtc=clock();
      return ordinal;
   }
   function stateFor(scope,n) {
      var row=stages.get(scope.arm);
      need(row && n===row.sequence && scopeIs(scope,row.scope),"DECAM_NATIVE_HOOK_STAGE");
      guard(row);
      return row;
   }
   arms.forEach(function(arm,index){
      var sequence=index+1, current=plan.stages[arm], inputs=environment.inputs[arm];
      var scope=Object.freeze(Object.assign({},plan.scope,{field:"Orion",arm:arm,invocation:current.invocation}));
      var stageFiles=environment.createStageFiles(environment.directory,sequence,
          function(){return admitted(scope,sequence);},io);
      need(current.spfc.outputXisf===stageFiles.path("calibratedImage") &&
           current.mgc.inputXisf===stageFiles.path("calibratedImage") &&
           current.mgc.outputXisf===stageFiles.path("model") &&
           current.spfc.inputFits===inputs.fits.path &&
           current.spfc.inputFitsSha256===inputs.fits.sha256 && inputs.binding.inputSha256===inputs.fits.sha256,
           "DECAM_NATIVE_HOOK_PLAN_PATH");
      stages.set(arm,{scope:scope,sequence:sequence,plan:current,inputs:inputs,files:stageFiles,
                 ready:null,mgc:null,frozen:false});
   });
   return {
      readRequest:function(n,limit){return requestIO.readRequest(n,limit);},
      hashAscii:function(text){return requestIO.hashAscii(text);},
      verifyRequest:function(scope,n,digest){
         var state=stages.get(scope.arm);
         if (!state || !scopeIs(scope,state.scope) || n!==state.sequence || admitted(state.scope,n)!==true)
            return false;
         return requestIO.readRequest(n,65536).sha256===digest;
      },
      spfcHooks:function(scope,n){
         var state=stateFor(scope,n);
         return {
            assertAdmittedInput:function(p,path){
               guard(state);
               need(path===state.plan.spfc.inputFits && p.inputFitsSha256===state.inputs.fits.sha256 &&
                    pinsEqual(inspect(path,state.inputs.fits.byteLength),state.inputs.fits),
                    "DECAM_NATIVE_HOOK_INPUT_FITS");
               guard(state);
            },
            assertFreshOutput:function(p,path){
               expectOutput(state,"calibratedImage",path);
               need(!io.exists(path),"DECAM_NATIVE_HOOK_OUTPUT_COLLISION");
            },
            holdSavedOutput:function(p,path){
               expectOutput(state,"calibratedImage",path);
               // The parent acquires file custody when verifyFullProduct receives this pin.
               return Object.assign(inspect(path,80*1024*1024),{close:function(){}});
            },
            mark:function(name){return mark(state,name);},
            publishSpfcObservation:function(p,observed,row){
               guard(state);
               need(observed.sha256===row.formatReadback.xisfSha256 &&
                    row.formatReadback.arm===state.scope.arm,"DECAM_NATIVE_HOOK_SPFC_OBSERVATION");
               return row;
            }
         };
      },
      holdCalibration:function(scope,n,spfc){
         var state=stateFor(scope,n);
         need(state.ready===null,"DECAM_NATIVE_HOOK_REPLAY");
         state.ready=seals.sealDecamCalibration(state.scope,state.inputs.binding,spfc,state.files);
         return state.ready;
      },
      mgcHooks:function(scope,n,ready){
         var state=stateFor(scope,n);
         need(state.ready===ready && state.mgc===null,"DECAM_NATIVE_HOOK_MGC_ORDER");
         return {
            assertAdmittedInput:function(p,path){
               guard(state);
               need(path===state.files.path("calibratedImage") &&
                    pinsEqual(inspect(path,ready.outputPin.byteLength),ready.outputPin),"DECAM_NATIVE_HOOK_INPUT_XISF");
               guard(state);
            },
            assertConsoleExclusive:function(){
               guard(state);
               need(environment.assertConsoleExclusive(state.scope,state.sequence)===true,
                    "DECAM_NATIVE_HOOK_CONSOLE_SCOPE");
            },
            assertFreshOutput:function(p,path){
               expectOutput(state,"model",path);
               need(!io.exists(path),"DECAM_NATIVE_HOOK_OUTPUT_COLLISION");
            },
            mark:function(name){return mark(state,name);},
            retainConsole:function(p,raw){
               guard(state);
               return state.files.writeConsole(raw);
            },
            holdSavedModel:function(p,path){
               expectOutput(state,"model",path);
               return Object.assign(inspect(path,80*1024*1024),{close:function(){}});
            },
            retainModelEvidence:function(p,observed,readback){
               guard(state);
               var model=state.files.pinOutput("model",observed.sha256);
               need(pinsEqual(model,observed),"DECAM_NATIVE_HOOK_MODEL_DRIFT");
               return Object.assign({pin:model},readback);
            },
            publishMgcEvidence:function(p,observation){
               guard(state);
               state.mgc=observation;
               return observation;
            }
         };
      },
      freezeEvidence:function(scope,n,ready,mgc){
         var state=stateFor(scope,n);
         need(state.ready===ready && state.mgc===mgc && !state.frozen,"DECAM_NATIVE_HOOK_EVIDENCE_ORDER");
         state.frozen=true;
         return seals.sealDecamMgcEvidence(state.scope,ready,mgc,state.files,
                                            {startUtc:state.startUtc,endUtc:state.endUtc});
      }
   };
}

if (typeof module!=="undefined") module.exports={createDifferentialNativeOperations};
