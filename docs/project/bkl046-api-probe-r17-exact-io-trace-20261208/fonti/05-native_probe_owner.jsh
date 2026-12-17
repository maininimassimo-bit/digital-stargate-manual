/* Definitions only. The reviewed external owner supplies actual runtime,
 * callbacks and one operation binding. No launch, File, ImageWindow or close.
 * JSON bindings and this receipt grant no process or resource authority.
 */
function DSGCalibrationApiProbeOwner(host,binding,guard,writeReceipt){
   function need(ok,why){if(!ok)throw Error('CAL_API_OWNER_'+why);}
   need(host && typeof host.CryptographicHash==='function' && typeof host.ByteArray==='function' &&
        typeof DSGCalibrationPairCompatibilityProbe==='function' && typeof guard==='function' && typeof writeReceipt==='function','DEPENDENCIES');
   need(binding && Object.getPrototypeOf(binding)===Object.prototype && Object.getOwnPropertyNames(binding).sort().join(',')==='implementationSha256,operationRef,planSha256,sessionNonce','BINDING');
   if(typeof Object.getOwnPropertySymbols==='function')need(Object.getOwnPropertySymbols(binding).length===0,'BINDING');
   var names=['operationRef','sessionNonce','planSha256','implementationSha256'],snapshot={};
   for(var field=0;field<names.length;++field){
      var descriptor=Object.getOwnPropertyDescriptor(binding,names[field]);
      need(descriptor && Object.prototype.hasOwnProperty.call(descriptor,'value') && descriptor.enumerable && typeof descriptor.value==='string','BINDING_DATA');
      snapshot[names[field]]=descriptor.value;
   }
   binding=snapshot;
   need(/^[a-f0-9]{32}$/.test(binding.operationRef) && /^[a-f0-9]{32}$/.test(binding.sessionNonce) &&
        /^[a-f0-9]{64}$/.test(binding.planSha256) && /^[a-f0-9]{64}$/.test(binding.implementationSha256),'BINDING_DIGESTS');
   var firstGuardError=null,guardFailed=false,hashCalls=0,NativeHash=host.CryptographicHash,NativeBytes=host.ByteArray;
   function check(){
      if(guardFailed)throw firstGuardError;
      try{need(guard()===undefined,'GUARD_VERIFY_OR_THROW');}
      catch(error){guardFailed=true;firstGuardError=error;throw error;}
   }
   check();
   var runtime=host.runtime;
   need(runtime && Object.keys(runtime).sort().join(',')==='build,major,minor,release' &&
        runtime.major===1 && runtime.minor===9 && runtime.release===6 && runtime.build===1719,'EXACT_RUNTIME');
   function hash(bytes){
      check();++hashCalls;
      // Same byte conversion and algorithm as the original R6 owning launcher.
      var value=new NativeHash(256).hash(new NativeBytes(bytes)).toHex();
      need(typeof value==='string' && /^[a-f0-9]{64}$/.test(value),'SHA256_RESULT');check();return value;
   }
   var state='PROBE_ERROR',probe=null,diagnostic=null,knownAnswer=false;
   try{
      var abc=new Uint8Array(3);abc[0]=97;abc[1]=98;abc[2]=99;
      need(hash(abc)==='ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad','SHA256_KNOWN_ANSWER');knownAnswer=true;
      probe=DSGCalibrationPairCompatibilityProbe(hash,check);
      need(probe && probe.protocol==='DSG_CALIBRATION_PAIR_COMPATIBILITY_PROBE_V1' &&
           probe.state==='PASS_SYNTHETIC_API_CONTRACT_ONLY' && probe.hashCallbacks===4 &&
           probe.samplesPerInput===4 && probe.forgedViewRejectedBeforeHash===true &&
           probe.scientificValidation==='NOT_VALIDATED' && hashCalls===5,'EXACT_PROBE_RESULT');
      state='PROBE_PASSED';
   }catch(error){
      if(guardFailed)throw firstGuardError;
      var message;
      try{
         var observable=error!==null && error!==undefined;
         message=observable && typeof error.message==='string'?error.message:String(error);
         diagnostic={name:observable && typeof error.name==='string'?error.name:'UNKNOWN',message:message,
            stack:observable && typeof error.stack==='string'?error.stack:null};
      }catch(observationError){throw error;}
      if(/^CAL_PAIR_ADAPTER_TYPED_ARRAY_INTRINSIC_REQUIRED_(length|byteLength|buffer)$/.test(message) && knownAnswer && hashCalls===3)
         state='CAPABILITY_UNSUPPORTED';
      probe=null;
   }
   check();
   var receipt={protocol:'DSG_CALIBRATION_API_PROBE_RESULT_V1',state:state,binding:JSON.parse(JSON.stringify(binding)),
      runtime:{major:runtime.major,minor:runtime.minor,release:runtime.release,build:runtime.build},
      sha256KnownAnswerPassed:knownAnswer,hashCallbacks:hashCalls,probe:probe,error:diagnostic,
      realAstronomicalPixelsRead:false,sourceIdentityAuthenticated:false,nativeAdmissionGranted:false,
      physicalGainQualified:false,readNoiseQualified:false,qualifiedControls:0,fullPhysicalVariance:null,
      significance:null,scientificValidation:'NOT_VALIDATED'};
   var raw=JSON.stringify(receipt);need(raw.length<=65536,'RECEIPT_BOUND');check();
   // One immutable string, one writer call. A writer error is not retried and
   // must remain a held execution in the external original owner.
   need(writeReceipt(raw)===undefined,'WRITER_VERIFY_OR_THROW');check();return receipt;
}
