/* Candidate pure bridge: native mapped UInt16 -> payload-checked canonical copies.
 * Load the unchanged frame verifier and approved canonical pair core first.
 * The original locked payload digests and callbacks MUST come from the reviewed
 * owning wrapper. Digests and this result do not authenticate source/session.
 * Callbacks are trusted synchronous code and must not mutate samples/regions.
 * No File/ImageWindow/process APIs, native admission, device or send authority.
 */
function DSGCalibrationPairNativeAdapter(left,right,width,height,regions,leftPayloadSha256,rightPayloadSha256,hashBytes,guard) {
   function need(v,c){if(!v)throw Error('CAL_PAIR_ADAPTER_'+c);}
   need(typeof guard==='function' && typeof hashBytes==='function','CALLBACKS');
   need(typeof DSGCalibrationUInt16Frame==='function' && typeof DSGCalibrationPairStatistics==='function','DEPENDENCIES');
   var verifyFrame=DSGCalibrationUInt16Frame,inspectPair=DSGCalibrationPairStatistics;
   guard();
   need(Number.isInteger(width) && Number.isInteger(height) && width>=1 && height>=1 &&
        width<=2752 && height<=2160 && width*height>=2,'GEOMETRY');
   var count=width*height;
   // Read-only intrinsic getters validate the internal typed-array slots.
   // Do not use ArrayBuffer.isView: it is absent in the observed PJSR runtime.
   // No set/subarray/species constructor or sample write is used for validation.
   function viewGetter(name){
      var proto=Float64Array.prototype;
      for(var depth=0;proto!==null && depth<8;++depth){
         var descriptor=Object.getOwnPropertyDescriptor(proto,name);
         if(descriptor && typeof descriptor.get==='function')return descriptor.get;
         proto=Object.getPrototypeOf(proto);
      }
      throw Error('CAL_PAIR_ADAPTER_TYPED_ARRAY_INTRINSIC_REQUIRED_'+name);
   }
   var viewLength=viewGetter('length'),viewByteLength=viewGetter('byteLength'),viewBuffer=viewGetter('buffer');
   function samples(value){
      need(value instanceof Float64Array && Object.getPrototypeOf(value)===Float64Array.prototype,'SAMPLES');
      var length,byteLength,buffer;
      try{length=viewLength.call(value);byteLength=viewByteLength.call(value);buffer=viewBuffer.call(value);}
      catch(error){throw Error('CAL_PAIR_ADAPTER_SAMPLES');}
      need(length===count && byteLength===8*count && value.length===count,'SAMPLES');
      if(typeof SharedArrayBuffer!=='undefined')need(!(buffer instanceof SharedArrayBuffer),'SHARED_BUFFER');
   }
   samples(left);samples(right);
   need(typeof leftPayloadSha256==='string' && /^[a-f0-9]{64}$/.test(leftPayloadSha256) &&
        typeof rightPayloadSha256==='string' && /^[a-f0-9]{64}$/.test(rightPayloadSha256),'PAYLOAD_PINS');
   function regionCopy(value){
      need(Array.isArray(value) && value.length>=1 && value.length<=9,'REGIONS');
      var result=[];
      for(var i=0;i<value.length;++i){
         var r=value[i];
         need(r && typeof r==='object' && !Array.isArray(r) &&
              Object.keys(r).sort().join(',')==='height,regionRef,width,x,y','REGION_FIELDS');
         if(typeof Object.getOwnPropertySymbols==='function')need(Object.getOwnPropertySymbols(r).length===0,'REGION_SYMBOLS');
         var copy={},keys=['regionRef','x','y','width','height'];
         for(var k=0;k<keys.length;++k){
            var d=Object.getOwnPropertyDescriptor(r,keys[k]);
            need(d && Object.prototype.hasOwnProperty.call(d,'value') && d.enumerable,'REGION_ACCESSOR');
            copy[keys[k]]=d.value;
         }
         result.push(copy);
      }
      return result;
   }
   var regionSnapshot=regionCopy(regions);
   guard();
   var a=new Float64Array(count),b=new Float64Array(count);
   for(var i=0;i<count;++i){
      if(i%4096===0)guard();
      a[i]=left[i];b[i]=right[i];
   }
   // Snapshot arrays are private; callbacks receive only the reconstructed
   // byte buffers owned by the existing frame verifier, never these snapshots.
   var verifiedLeft=verifyFrame(a,width,height,regionSnapshot,leftPayloadSha256,hashBytes,guard);
   var verifiedRight=verifyFrame(b,width,height,regionSnapshot,rightPayloadSha256,hashBytes,guard);
   guard();
   var canonicalLeft=new Float64Array(count),canonicalRight=new Float64Array(count);
   var changed=[0,0],maxError=[0,0];
   for(var p=0;p<count;++p){
      if(p%4096===0)guard();
      var av=Math.round(a[p]*65535)/65535,bv=Math.round(b[p]*65535)/65535;
      canonicalLeft[p]=av;canonicalRight[p]=bv;
      if(!Object.is(a[p],av))++changed[0];if(!Object.is(b[p],bv))++changed[1];
      maxError[0]=Math.max(maxError[0],Math.abs(a[p]-av));
      maxError[1]=Math.max(maxError[1],Math.abs(b[p]-bv));
   }
   // Both original payload digests were checked before the first statistic.
   var statistics=inspectPair(canonicalLeft,canonicalRight,width,height,regionSnapshot,guard);
   guard();samples(left);samples(right);
   for(var check=0;check<count;++check){
      if(check%4096===0)guard();
      need(Object.is(left[check],a[check]) && Object.is(right[check],b[check]),'ORIGINAL_BUFFER_CHANGED');
   }
   var currentRegions=regionCopy(regions);
   need(JSON.stringify(currentRegions)===JSON.stringify(regionSnapshot),'REGIONS_CHANGED');
   need(maxError[0]===verifiedLeft.maximumAbsoluteNormalizationError &&
        maxError[1]===verifiedRight.maximumAbsoluteNormalizationError,'CANONICALIZATION_DIAGNOSTIC');
   return {protocol:'DSG_CALIBRATION_PAIR_CANONICAL_ADAPTER_V1',
      frameMappings:{left:verifiedLeft,right:verifiedRight},statistics:statistics,
      canonicalization:{encoding:'XISF_UINT16_LE_ROW_MAJOR',normalization:'ADU_DIV_65535',
         samplesPerInput:count,changedFloatingValues:changed,maximumAbsoluteChanges:maxError,
         originalNormalizationTolerance:2*Math.pow(2,-52),
         policy:'PAYLOAD_CHECK_BEFORE_CANONICAL_COPY_NO_BLIND_ROUNDING',
         originalBufferWritesByAdapter:0,returnedSampleBuffers:false,
         bufferRecheck:'LOCAL_COMPARISON_UNDER_TRUSTED_SYNCHRONOUS_CALLBACK_PRECONDITION'},
      sourceIdentityAuthenticated:false,originalSessionAuthenticated:false,nativeExecutionAuthorized:false,
      physicalGainQualified:false,readNoiseQualified:false,qualifiedControls:0,
      fullPhysicalVariance:null,significance:null,scientificValidation:'NOT_VALIDATED'};
}
