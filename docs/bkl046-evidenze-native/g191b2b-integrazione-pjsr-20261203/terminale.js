/* The called bootstrap owns the bridge. Only a verified seal and clean exit produce a marker. */
function finishG191B2BApertureBootstrap(bootstrap, retained, writeLine) {
   var binding = bootstrap.binding;
   var uuid = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
   var hex = /^[a-f0-9]{64}$/;
   if (!binding || !uuid.test(binding.requestId) || !uuid.test(binding.reservation) ||
       !hex.test(binding.subjectSha256) || !hex.test(binding.admissionBindingSha256))
      throw Error("G191_TERMINAL_BINDING");
   var sealed;
   var result = runIgapsOwnedBootstrap(bootstrap, retained, {
      openStorage: function(bridge, expected) {
         var stream = openIgapsStorageStream(bridge, expected, 24000);
         return {
            beginExclusive: stream.beginExclusive,
            resolveReadOnlyInput: stream.resolveReadOnlyInput,
            sealExclusive: function(name, bytes, digest) {
               if (sealed !== undefined || name !== "uscite.json" || !hex.test(digest))
                  throw Error("G191_TERMINAL_SEAL_SCOPE");
               var info = stream.sealExclusive(name, bytes, digest);
               if (!info || info.name !== name || info.sha256 !== digest || info.bytes !== bytes.length)
                  throw Error("G191_TERMINAL_SEAL_RECEIPT");
               sealed = digest;
               return info;
            }
         };
      },
      createAdapter: createIgapsPjsrAdapter,
      runNumericalBody: function(_, adapter) {
         var numerical = evaluateG191B2BAperture(adapter);
         if (!numerical || numerical.cases.length !== 4)
            throw Error("G191_TERMINAL_CASES");
         adapter.sealNumericalInventory(numerical);
         return numerical;
      }
   });
   if (!sealed || retained.resources.length || retained.failures.length || retained.processes.length)
      throw Error("G191_TERMINAL_NOT_READY");
   writeLine(["DSG_BKL046_G191B2B_TERMINAL_V1",binding.requestId,binding.reservation,
              binding.subjectSha256,binding.admissionBindingSha256,sealed].join(" "));
   return result;
}
