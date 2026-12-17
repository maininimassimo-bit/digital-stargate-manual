/* Publish the terminal line only after the reviewed bridge exited normally. */
function finishIgapsNumericalBootstrap(bootstrap, retained, modules, writeLine) {
   var pin;
   var adapted = {
      createAdapter: modules.createAdapter,
      runNumericalBody: modules.runNumericalBody,
      sample: modules.sample,
      openStorage: function(bridge, binding) {
         var io=modules.openStorage(bridge,binding);
         return {
            resolveReadOnlyInput: io.resolveReadOnlyInput,
            beginExclusive: io.beginExclusive,
            stageExclusive: io.stageExclusive,
            sealExclusive: function(name,bytes,digest) {
               if (pin !== undefined || name !== "uscite.json" || !/^[a-f0-9]{64}$/.test(digest))
                  throw Error("IGAPS_TERMINAL_SEAL_SCOPE");
               var result=io.sealExclusive(name,bytes,digest);
               if (!result || result.name!==name || result.sha256!==digest)
                  throw Error("IGAPS_TERMINAL_SEAL_RECEIPT");
               pin=digest;
               return result;
            }
         };
      }
   };
   var result=runIgapsOwnedBootstrap(bootstrap,retained,adapted);
   if (!result || result.stagedImages!==2660 || result.numericalInventorySealed!==true ||
       !pin || retained.resources.length!==0 || retained.failures.length!==0 ||
       retained.processes.length!==0)
      throw Error("IGAPS_TERMINAL_NOT_READY");
   var b=bootstrap.binding;
   if (!/^[a-f0-9-]{36}$/.test(b.requestId) || !/^[a-f0-9-]{36}$/.test(b.reservation) ||
       !/^[a-f0-9]{64}$/.test(b.subjectSha256) || !/^[a-f0-9]{64}$/.test(b.admissionBindingSha256))
      throw Error("IGAPS_TERMINAL_BINDING");
   writeLine(["DSG_BKL046_IGAPS_TERMINAL_V1",b.requestId,b.reservation,b.subjectSha256,
              b.admissionBindingSha256,pin].join(" "));
   return result;
}
