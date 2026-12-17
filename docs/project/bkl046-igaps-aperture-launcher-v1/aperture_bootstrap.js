/* One named operation. All filesystem access belongs to the verified bridge. */
function runIgapsApertureBootstrap(bootstrap, retained) {
   var operation="BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001";
   var pin="d1ef8fda6debe6ec011867077284c7b80d8f6e5203b402595fa61a00daed081f";
   var binding=bootstrap && bootstrap.binding;
   if (!bootstrap || bootstrap.used!==false || !retained || !Array.isArray(retained.processes) ||
       !Array.isArray(retained.failures) || !binding || binding.operation!==operation ||
       binding.inputManifestSha256!==pin)
      throw Error("IGAPS_APERTURE_BOOTSTRAP_CONTEXT");
   bootstrap.used=true;
   var bridge=new ExternalProcess();
   retained.processes.push(bridge);
   var primaryFailed=false, primary, seal;
   try {
      bridge.start(bootstrap.nodeExecutable,[bootstrap.bootstrapEntry,bootstrap.generatedDescriptor]);
      if (!bridge.waitForStarted(5000) || !bridge.isRunning)
         throw Error("IGAPS_APERTURE_BRIDGE_NOT_STARTED");
      var io=openIgapsApertureStream(bridge,binding,24000);
      seal=runBkl046ApertureBankV1({used:false,inputManifestSha256:pin},io);
   } catch (error) {
      primaryFailed=true;
      primary=error;
      retained.failures.push(error);
   }
   try {
      bridge.closeStandardInput();
      if (!bridge.waitForFinished(15000) || bridge.isRunning || bridge.exitCode!==0 ||
          bridge.exitStatus!==ProcessExitStatus.Normal)
         throw Error("IGAPS_APERTURE_BRIDGE_EXIT_UNCERTAIN");
      var index=retained.processes.indexOf(bridge);
      if (index<0) throw Error("IGAPS_APERTURE_UNRETAINED_BRIDGE");
      retained.processes.splice(index,1);
   } catch (cleanup) {
      var fault=Error("IGAPS_APERTURE_BRIDGE_RETAINED");
      fault.primary=primary;
      fault.cleanup=cleanup;
      fault.bridge=bridge;
      retained.failures.push(fault);
      throw fault;
   }
   if (primaryFailed) throw primary;
   if (!seal || seal.caseCount!==562 || !/^[a-f0-9]{64}$/.test(seal.sha256) ||
       retained.processes.length || retained.failures.length)
      throw Error("IGAPS_APERTURE_TERMINAL_RECEIPT");
   return ["DSG_BKL046_IGAPS_APERTURE_TERMINAL_V1",binding.requestId,binding.reservation,
           binding.subjectSha256,binding.admissionBindingSha256,seal.sha256].join(" ");
}
