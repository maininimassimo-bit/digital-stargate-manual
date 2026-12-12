/* Callable only from the reviewed PixInsight script entry. */
function runIgapsOwnedBootstrap(bootstrap, retained, modules) {
   if (!bootstrap || bootstrap.used !== false || !retained || !modules ||
       typeof bootstrap.nodeExecutable !== "string" || typeof bootstrap.bootstrapEntry !== "string" ||
       typeof bootstrap.generatedDescriptor !== "string" || !Array.isArray(retained.processes))
      throw Error("IGAPS_PJSR_BOOTSTRAP_CONTEXT");
   bootstrap.used = true;
   var bridge = new ExternalProcess();
   retained.processes.push(bridge);
   var primaryFailed=false, primary, result;
   try {
      bridge.start(bootstrap.nodeExecutable,[bootstrap.bootstrapEntry,bootstrap.generatedDescriptor]);
      if (!bridge.waitForStarted(5000) || !bridge.isRunning)
         throw Error("IGAPS_PJSR_BRIDGE_NOT_STARTED");
      var storage=modules.openStorage(bridge,bootstrap.binding);
      var adapter=modules.createAdapter(storage,retained,15);
      result=modules.runNumericalBody({consumed:false},adapter,modules.sample);
   } catch (error) {
      primaryFailed=true;
      primary=error;
   }
   try {
      bridge.closeStandardInput();
      if (!bridge.waitForFinished(10000) || bridge.isRunning || bridge.exitCode !== 0 || bridge.exitStatus !== ProcessExitStatus.Normal)
         throw Error("IGAPS_PJSR_BRIDGE_EXIT_NOT_CONFIRMED");
      var index=retained.processes.indexOf(bridge);
      if (index<0) throw Error("IGAPS_PJSR_BRIDGE_NOT_RETAINED");
      retained.processes.splice(index,1);
   } catch (cleanup) {
      var failure=Error("IGAPS_PJSR_BRIDGE_RETAINED");
      failure.primaryFailed=primaryFailed;
      failure.primary=primary;
      failure.cleanup=cleanup;
      failure.bridge=bridge;
      throw failure;
   }
   if (primaryFailed) throw primary;
   return result;
}
