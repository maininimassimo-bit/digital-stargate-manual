/* PixInsight JavaScript numerical body. The admitted parent owns all I/O. */
function bkl046ApertureFluxV1(values, annulusCount) {
   function compensated(samples, count) {
      if (!Array.isArray(samples) || samples.length !== count)
         throw Error("IGAPS_APERTURE_LENGTH");
      var sum=0, correction=0;
      for (var i=0; i<count; ++i) {
         var sample=samples[i];
         if (typeof sample !== "number" || !isFinite(sample))
            throw Error("IGAPS_APERTURE_NONFINITE");
         var adjusted=sample-correction;
         var next=sum+adjusted;
         correction=(next-sum)-adjusted;
         sum=next;
      }
      if (!isFinite(sum))
         throw Error("IGAPS_APERTURE_SUM");
      return sum;
   }
   if (!values || Object.keys(values).sort().join(",") !== "annulus,core")
      throw Error("IGAPS_APERTURE_SAMPLE_FIELDS");
   var result=compensated(values.core,49)-49*compensated(values.annulus,annulusCount)/annulusCount;
   if (!isFinite(result))
      throw Error("IGAPS_APERTURE_FLUX");
   return result;
}

function runBkl046ApertureBankV1(context, io) {
   var exact=/^[a-f0-9]{64}$/;
   if (!context || context.used !== false || !exact.test(context.inputManifestSha256) || !io)
      throw Error("IGAPS_APERTURE_CONTEXT");
   context.used=true;
   var verified=io.readManifest(context.inputManifestSha256);
   if (!verified || verified.sha256 !== context.inputManifestSha256)
      throw Error("IGAPS_APERTURE_MANIFEST_PIN");
   var manifest=verified.value;
   if (manifest.schema !== "BKL046_IGAPS_NATIVE_APERTURE_BANK_V1" ||
       manifest.operation !== "BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001" ||
       !Array.isArray(manifest.cases) || manifest.cases.length !== 562 || manifest.caseCount !== 562 ||
       !exact.test(manifest.inputSha256) || !exact.test(manifest.protocolSha256) || manifest.pixelsInCore !== 49 ||
       manifest.pixelsInAnnulus !== 248 ||
       Object.keys(manifest).sort().join(",") !==
          "caseCount,cases,inputSha256,operation,pixelsInAnnulus,pixelsInCore,protocolSha256,schema")
      throw Error("IGAPS_APERTURE_MANIFEST_DOMAIN");
   var seen=Object.create(null);
   var receipts=[];
   manifest.cases.forEach(function(expected) {
      if (!/^[0-9]{4}-[0-9]{4}$/.test(expected.id) || seen[expected.id] ||
          Object.keys(expected).sort().join(",") !== "bytes,id,sha256" ||
          !Number.isSafeInteger(expected.bytes) || expected.bytes <= 0 || expected.bytes > 30000 ||
          !exact.test(expected.sha256))
         throw Error("IGAPS_APERTURE_CASE");
      seen[expected.id]=true;
      var input=io.readCase(expected);
      if (!input || input.sha256 !== expected.sha256 || input.bytes !== expected.bytes ||
          input.value.id !== expected.id || Object.keys(input.value).sort().join(",") !== "A,B,id")
         throw Error("IGAPS_APERTURE_INPUT_PIN");
      var row={id:expected.id,
         fluxA:bkl046ApertureFluxV1(input.value.A,manifest.pixelsInAnnulus),
         fluxB:bkl046ApertureFluxV1(input.value.B,manifest.pixelsInAnnulus)};
      var receipt=io.stage(row);
      if (!receipt || receipt.id !== expected.id || !exact.test(receipt.sha256))
         throw Error("IGAPS_APERTURE_STAGE");
      receipts.push(receipt);
   });
   var seal=io.seal({inputManifestSha256:context.inputManifestSha256,caseCount:receipts.length,cases:receipts});
   if (!seal || seal.caseCount !== 562 || !exact.test(seal.sha256))
      throw Error("IGAPS_APERTURE_SEAL");
   return seal;
}

if (typeof module !== "undefined")
   module.exports={bkl046ApertureFluxV1:bkl046ApertureFluxV1,runBkl046ApertureBankV1:runBkl046ApertureBankV1};
