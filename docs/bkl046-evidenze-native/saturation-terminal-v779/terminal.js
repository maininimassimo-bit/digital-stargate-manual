/* Entry component for a supervisor that has verified the canonical R4 binding. */
function finishSaturationNumericalBootstrap(bootstrap, retained, writeLine) {
   var b=bootstrap.binding;
   var uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
   var hex=/^[a-f0-9]{64}$/;
   if (!b || !uuid.test(b.requestId) || !uuid.test(b.reservation) ||
       !hex.test(b.subjectSha256) || !hex.test(b.admissionBindingSha256))
      throw Error("SATURATION_TERMINAL_BINDING");
   var sealed;
   var output=runIgapsOwnedBootstrap(bootstrap,retained,{
      openStorage:function(bridge,binding) {
         var stream=openIgapsStorageStream(bridge,binding);
         return {
            beginExclusive:stream.beginExclusive,
            resolveReadOnlyInput:stream.resolveReadOnlyInput,
            stageExclusive:stream.stageExclusive,
            sealExclusive:function(name,bytes,digest) {
               if (sealed !== undefined || name !== "uscite.json" || !hex.test(digest))
                  throw Error("SATURATION_TERMINAL_SEAL_SCOPE");
               var info=stream.sealExclusive(name,bytes,digest);
               if (!info || info.name!==name || info.sha256!==digest || info.bytes!==bytes.length)
                  throw Error("SATURATION_TERMINAL_SEAL_RECEIPT");
               sealed=digest;
               return info;
            }
         };
      },
      createAdapter:createIgapsPjsrAdapter,
      runNumericalBody:function(_,adapter){return evaluateSaturationFixture(adapter);}
   });
   if (!output || output.cases!==32 || output.checks!==160 || output.apertureRefusals!==2 ||
       !sealed || retained.resources.length || retained.failures.length || retained.processes.length)
      throw Error("SATURATION_TERMINAL_NOT_READY");
   writeLine(["DSG_BKL046_CAL9560_TERMINAL_V1",b.requestId,b.reservation,b.subjectSha256,
              b.admissionBindingSha256,sealed].join(" "));
   return output;
}