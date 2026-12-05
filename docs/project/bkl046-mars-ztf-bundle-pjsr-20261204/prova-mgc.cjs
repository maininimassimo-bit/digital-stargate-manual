"use strict";
const assert=require("node:assert/strict");
const {invokeModel:invokeZtfModel}=require("./bundle-pjsr.js");
const plan={inputXisf:"fixture.xisf",outputXisf:"model.xisf",databaseTable:[["U:/fixture/MARS-DR2-1.0.3-s08.xmars"]],
   atlasPath:"U:/fixture/MARS-DR2-1.0.3-s08.xmars",atlasSha256:"ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19",
   scope:{reservation:"fixture"},step:{command:"model",grayMARSFilter:"R",gradientScalePixels:1024,
      autoScaleFactors:false,enforceFieldLimits:true,allowMARSMosaics:false,edgeCorrection:false}};

function fixture(changes={}){
   const state={logging:false,started:0,ended:0,retained:0,dispatched:0,marked:[],held:0,published:0};
   let output=!!changes.collision;
   const bytes=Buffer.from("synthetic original console bytes\r\n");
   const orig=globalThis.console;
   globalThis.console={flush(){},
      beginLog(){assert.equal(state.logging,false);state.logging=true;state.started++;},
      endLog(){assert.equal(state.logging,true);state.logging=false;state.ended++;return changes.empty?Buffer.alloc(0):bytes;}};
   globalThis.File={exists:p=>p===plan.inputXisf || (p===plan.outputXisf && output)};
   globalThis.MultiscaleGradientCorrection=class{
      constructor(){
         this.isValid=!changes.invalid;
         for(const n of ["command","verbosity","inputFilePath","outputFilePath","autoScaleFactors",
            "gradientScale","enforceFieldLimits","allowMARSMosaics","edgeCorrection","useMARSDatabase",
            "marsDatabaseFiles","grayMARSFilter"])this[n]=null;
      }
      executeGlobal(){
         assert.equal(state.logging,true);state.dispatched++;
         if(changes.throws)throw Error("synthetic native exception");
         output=(!changes.invalid || changes.unexpectedOutput)&&!changes.noModel;
         return !changes.invalid;
      }
   };
   globalThis.FileFormat=class{};
   globalThis.FileFormatInstance=class {
      open(path){assert.equal(path,plan.outputXisf);return [{ieeefpSampleFormat:true}];}
      readImage(){return true;}
      close(){}
   };
   globalThis.Rect=class {constructor(x0,y0,x1,y1){Object.assign(this,{x0,y0,x1,y1});}};
   globalThis.Image=class {
      constructor(){Object.assign(this,{width:3072,height:3080,numberOfChannels:1,numberOfNominalChannels:1,isReal:true});}
      getSamples(values){values.fill(changes.corruptModel ? NaN : .01);}
      free(){}
   };
   const hooks={
      assertAtlasIdentity(){return !changes.changedAtlas && !(changes.lateAtlasDrift && state.dispatched > 0);},
      assertAdmittedInput(p,path){assert.equal(p,plan);assert.equal(path,plan.inputXisf);},
      assertConsoleExclusive(){if(changes.consoleOccupied)throw Error("FIXTURE_CONSOLE_OCCUPIED");},
      assertFreshOutput(p,path){assert.equal(path,plan.outputXisf);},
      mark(name){state.marked.push(name);return state.marked.length;},
      retainConsole(p,raw){assert.equal(raw,bytes);state.retained++;return "digest-fixture";},
      holdSavedModel(){return {close(){state.held++;}};},
      retainModelEvidence(p,h,e){assert.equal(e.readWithoutNormalization,true);return e;},
      publishMgcEvidence(p,e){state.published++;return e;}
   };
   return {state,run(){try{return invokeZtfModel(plan,hooks);}finally{globalThis.console=orig;}}};
}

for(const [flag,outcome] of [[null,"MODEL_READ_BACK"],["invalid","NATIVE_CAUSE_UNPROVEN"],
                            ["throws","NATIVE_CALL_INCOMPLETE"]]){
   const f=fixture(flag?{[flag]:true}:{});
   const result=f.run();
   assert.equal(result.outcome,outcome);
   assert.equal(result.console,"digest-fixture");
   assert.deepEqual([f.state.started,f.state.ended,f.state.retained,f.state.dispatched,f.state.published],[1,1,1,1,1]);
   assert.deepEqual(f.state.marked,flag?["MGC_START","MGC_END"]:["MGC_START","MGC_END","MGC_MODEL_READBACK"]);
   assert.equal(f.state.held,flag?0:1);
}
const unexpected=fixture({invalid:true,unexpectedOutput:true});
assert.equal(unexpected.run().outcome,"UNEXPECTED_OUTPUT_ON_FAILURE");
for(const [flag,error,dispatched,retained,held] of [
   ["changedAtlas","ZTF_MGC_ATLAS_UNVERIFIED",0,0,0],
   ["lateAtlasDrift","ZTF_MGC_ATLAS_CHANGED",1,1,0],
   ["collision","MGC_CAPTURE_PATHS",0,0,0],["consoleOccupied","FIXTURE_CONSOLE_OCCUPIED",0,0,0],
   ["empty","MGC_CAPTURE_CONSOLE_LENGTH",1,0,0],["noModel","MGC_CAPTURE_MODEL_MISSING",1,1,0],
   ["corruptModel","MGC_MODEL_NONFINITE",1,1,1]]){
   const f=fixture({[flag]:true});
   assert.throws(f.run,new RegExp(error));
   assert.deepEqual([f.state.dispatched,f.state.retained,f.state.held,f.state.published],[dispatched,retained,held,0]);
}
console.log(JSON.stringify({captureCases:11,pjsrSimulated:true,nativeExecutions:0,scientificClosures:0}));