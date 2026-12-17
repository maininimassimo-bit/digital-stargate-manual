/* Pure microprobe definitions. No automatic execution, File, ImageWindow,
 * process launch or admission. Invoke only inside a separately reviewed owner.
 * All buffers here are new four-sample synthetic data, never source pixels.
 */
function DSGCalibrationPairCompatibilityProbe(hashBytes,guard){
   function need(ok,why){if(!ok)throw Error('CAL_PAIR_PROBE_'+why);}
   need(typeof DSGCalibrationPairNativeAdapter==='function' && typeof hashBytes==='function' && typeof guard==='function','DEPENDENCIES');
   guard();
   var left=new Float64Array(4),right=new Float64Array(4),leftBytes=new Uint8Array(8),rightBytes=new Uint8Array(8);
   for(var i=0;i<4;++i){
      var a=1000+i,b=900+i;left[i]=a/65535;right[i]=b/65535;
      leftBytes[2*i]=a&255;leftBytes[2*i+1]=a>>>8;
      rightBytes[2*i]=b&255;rightBytes[2*i+1]=b>>>8;
   }
   var hashCalls=0;
   function hash(bytes){++hashCalls;guard();var value=hashBytes(bytes);guard();return value;}
   var leftPin=hash(leftBytes),rightPin=hash(rightBytes),regions=[{regionRef:'SYNTHETIC-PROBE',x:0,y:0,width:2,height:2}];
   var result=DSGCalibrationPairNativeAdapter(left,right,2,2,regions,leftPin,rightPin,hash,guard);
   need(result.protocol==='DSG_CALIBRATION_PAIR_CANONICAL_ADAPTER_V1' && result.statistics.regions.length===2 && result.scientificValidation==='NOT_VALIDATED','EXACT_RESULT');
   need(hashCalls===4 && result.canonicalization.originalBufferWritesByAdapter===0,'HASH_AND_NO_INPUT_WRITE');
   for(var j=0;j<4;++j)need(left[j]===(1000+j)/65535 && right[j]===(900+j)/65535,'ORIGINAL_SYNTHETIC_VALUES');
   var fake=Object.create(Float64Array.prototype);Object.defineProperty(fake,'length',{value:4});
   var rejected=false;
   try{DSGCalibrationPairNativeAdapter(fake,right,2,2,regions,leftPin,rightPin,hash,guard);}
   catch(error){if(String(error.message)==='CAL_PAIR_ADAPTER_SAMPLES')rejected=true;else throw error;}
   need(rejected && hashCalls===4,'FORGED_VIEW_REJECTED_BEFORE_HASH');guard();
   return {protocol:'DSG_CALIBRATION_PAIR_COMPATIBILITY_PROBE_V1',state:'PASS_SYNTHETIC_API_CONTRACT_ONLY',
      samplesPerInput:4,hashCallbacks:hashCalls,forgedViewRejectedBeforeHash:true,readOnlyTypedArrayGettersUsed:true,
      realAstronomicalPixelsRead:false,sourceIdentityAuthenticated:false,nativeAdmissionGranted:false,
      physicalGainQualified:false,readNoiseQualified:false,qualifiedControls:0,fullPhysicalVariance:null,
      significance:null,scientificValidation:'NOT_VALIDATED'};
}
