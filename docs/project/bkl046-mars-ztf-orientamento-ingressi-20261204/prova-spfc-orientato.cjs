"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
Object.assign(globalThis,require("./spfc.js"),require("./rileggi-spfc.js"),require("./orienta.js"));
const {captureZtfSpfc} = require("./calibra-ztf-orientato.js");
const reference=JSON.parse(fs.readFileSync(process.argv[2],"utf8")).fields[process.argv[3]];
const samples=reference.sentinels;
const plan={inputFits:"fixture.fits",outputXisf:"fixture.xisf",reference,orientationPolicy:{transform:"direct",pixelCenterOffset:.5,maxArcsec:.05},
   grayFilterName:"BKL046 ZTF r SVO Relative v1",deviceQECurveName:"Ideal QE curve"};
const types=["F64Vector","F32Vector","I32Vector","Float64","UInt32"];
globalThis.PropertyType=Object.fromEntries(types.map((name,i)=>[name,i+1]));
globalThis.PropertyAttribute={Storable:1,Permanent:2};
globalThis.UndoFlag={NoSwapFile:0};
globalThis.ColorSpace={Gray:0};
globalThis.PixelSampleType={Float:0};

function fixture(changes={}) {
   const state={marks:[],inputGuards:0,execs:0,saves:0,closed:0,imagesFreed:0,viewsEnded:0,holdsClosed:0,published:0};
   const existing=new Set(["fixture.fits",...(changes.collision?["fixture.xisf"]:[])]);
   const values=new Map();
   const properties=[];
   function image(drift=false) {
      return {width:3072,height:3080,numberOfChannels:1,numberOfNominalChannels:1,isReal:true,
         sample(x,y,c){assert.equal(c,0); let v=samples.find(row=>row[0]===x&&row[1]===y)?.[2]; return drift?v+1:v;},
         free(){state.imagesFreed++;}};
   }
   globalThis.Image=class {constructor(){Object.assign(this,image(changes.outputDrift));}};
   globalThis.File={exists:p=>existing.has(p)};
   const view={
      id:"fixtureView",image:image(changes.inputDrift),properties:changes.precalibrated?["PCL:SPFC:Counts"]:[],
      beginProcess(flags){assert.equal(flags,0);},
      endProcess(){state.viewsEnded++;},
      setPropertyValue(id,value,type,flags){
         assert.equal(flags,3);
         if(changes.writePropertyFailure)throw Error("FIXTURE_WRITE_PROPERTY");
         properties.push([id,type]);
         values.set(id,type===PropertyType.F32Vector?value.map(Math.fround):value);
      }
   };
   const window={mainView:view,isNull:false,hasAstrometricSolution:!changes.noWcs,forceClose(){state.closed++;},
      imageToCelestial(x,y){
         const row=samples.find(row=>row[0]+.5===x && row[1]+.5===y);
         return row ? {x:row[3],y:row[4]} : null;
      },
      saveAs(path,query,allow,strict,verify,hints){
         assert.deepEqual([path,query,allow,strict,verify,hints],
            [plan.outputXisf,false,false,true,true,"non-interactive"]);
         state.saves++;existing.add(path);return !changes.saveFails;
      }};
   globalThis.ImageWindow={open(path,id,hints,copy){
      assert.deepEqual([path,id,hints,copy],
         [plan.inputFits,"","no-normalize non-interactive verbosity 0",true]);
      return changes.multiple?[window,window]:[window];
   }};
   globalThis.SpectrophotometricFluxCalibration=class {
      constructor(){
         for(const name of ["command","verbosity","inputFilePath","generateGraphs","generateStarMaps",
            "generateTextFiles","deviceQECurveName","deviceQECurve","narrowbandMode","grayFilterName","grayFilterTrCurve"])
            this[name]=null;
         this.inputViewId="";this.isValid=true;this.channelData=[[1.5,.1,8,2.1,2.2]];
         this.outputNormalizationFactor=1.1;this.outputVersion=1;
      }
      executeGlobal(){
         assert.deepEqual([this.inputFilePath,this.inputViewId],["","fixtureView"]);
         state.execs++;
         if(changes.changedCurve)this.deviceQECurveName="wrong";
         return !changes.nativeFails;
      }
   };
   globalThis.FileFormat=class {constructor(ext,read,write){this.canStoreImageProperties=true;}};
   globalThis.FileFormatInstance=class {
      open(){return [{ieeefpSampleFormat:true}];}
      readImage(){return true;}
      get imageProperties(){return changes.missingProperty?properties.slice(1):properties;}
      readImageProperty(id){return values.get(id);}
      close(){}
   };
   const hooks={
      assertReferencePins(){return !changes.unknownReference;}, assertEffectiveSpectra(){return !changes.noEffectiveSpectra && !(changes.lateSpectrumDrift && state.execs > 0);},
      assertAdmittedInput(p,path){assert.equal(path,plan.inputFits);state.inputGuards++;if(changes.refused)throw Error("FIXTURE_REFUSED");},
      mark(event){state.marks.push(event);return state.marks.length;},
      assertFreshOutput(p,path){assert.equal(path,plan.outputXisf);},
      holdSavedOutput(p,path){assert.equal(path,plan.outputXisf);return {close(){state.holdsClosed++;}};},
      publishSpfcObservation(p,hold,receipt){state.published++;return receipt;}
   };
   return {state,run:()=>captureZtfSpfc(plan,hooks)};
}
const good=fixture();
const result=good.run();
assert.deepEqual(good.state,{marks:["SPFC_CALIBRATION_START","SPFC_CALIBRATION_END","SPFC_XISF_READBACK"],
   inputGuards:2,execs:1,saves:1,closed:1,imagesFreed:1,viewsEnded:1,holdsClosed:1,published:1});
assert.deepEqual([result.startOrdinal,result.endOrdinal,result.xisfReadback.endOrdinal],[1,2,3]);
assert.equal(result.properties.length,7); assert.equal(result.orientation.transform,"direct");
assert.equal(result.xisfReadback.properties.length,7);

const faults=[
   ["noEffectiveSpectra","ZTF_SPFC_EFFECTIVE_SPECTRA_UNVERIFIED",0,1,0],
   ["lateSpectrumDrift","ZTF_SPFC_EFFECTIVE_SPECTRA_UNVERIFIED",1,1,0],
   ["unknownReference","ZTF_VIEW_REFERENCE_UNVERIFIED",0,0,0],["noWcs","ZTF_VIEW_GEOMETRY_OR_WCS",0,1,0],["collision","SPFC_CAPTURE_PATH",0,0,0],["refused","FIXTURE_REFUSED",0,0,0],
   ["multiple","SPFC_CAPTURE_FITS_COUNT",0,2,0],["inputDrift","ZTF_VIEW_NONUNIQUE_OR_INCOMPATIBLE",0,1,0],
   ["precalibrated","SPFC_CAPTURE_PRECALIBRATED",0,1,0],["nativeFails","SPFC_CAPTURE_CALIBRATION",1,1,0],
   ["changedCurve","SPFC_CAPTURE_SETTINGS",1,1,0],["writePropertyFailure","FIXTURE_WRITE_PROPERTY",1,1,0],
   ["saveFails","SPFC_CAPTURE_SAVE",1,1,0],["missingProperty","SPFC_PROPERTY_COUNT",1,1,1],
   ["outputDrift","SPFC_CAPTURE_PIXEL_READBACK",1,1,1]
];
for(const [name,error,execs,closed,holdsClosed] of faults){
   const f=fixture({[name]:true});
   assert.throws(f.run,new RegExp(error));
   assert.deepEqual([f.state.execs,f.state.closed,f.state.holdsClosed,f.state.published],[execs,closed,holdsClosed,0]);
}
console.log(JSON.stringify({cases:1+faults.length,pjsrSimulated:true,nativeExecutions:0,scientificClosures:0}));