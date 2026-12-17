/* Caller owns the instance, the one-shot workspace, and all filesystem access. */
function runIgapsBilinearNumericalBody(context, io, sample) {
   var manifestPin = "cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9";
   var phases = [[0,0],[8,0],[0,8],[8,8],[4,12]];
   var exposures = ["pointed","offset"];

   function requireCondition(condition, code) {
      if (!condition) throw Error(code);
   }

   function driveScope(resource, callback) {
      var primaryFailed = false, primaryError, result;
      try {
         result = callback(resource);
      } catch (failure) {
         primaryFailed = true;
         primaryError = failure;
      }
      try {
         io.release(resource);
      } catch (closeError) {
         var retained = Error("IGAPS_RESOURCE_RELEASE_FAILED");
         retained.primaryFailed = primaryFailed;
         retained.primary = primaryError;
         retained.releaseError = closeError;
         retained.resource = resource;
         throw retained;
      }
      if (primaryFailed) throw primaryError;
      return result;
   }

   requireCondition(context && context.consumed === false && io && typeof sample === "function",
                    "IGAPS_CONTEXT_INVALID");
   context.consumed = true;
   var source = io.readManifest(manifestPin);
   requireCondition(source && source.sha256 === manifestPin, "IGAPS_SOURCE_MANIFEST_HASH");
   var manifest = source.value;
   requireCondition(manifest && manifest.geometry.join(",") === "64,64" &&
                    manifest.interior.join(",") === "1,63" &&
                    manifest.cases.length === 266, "IGAPS_INPUT_DOMAIN");

   var staged = [], names = Object.create(null);
   try {
      io.begin();
      manifest.cases.forEach(function(row) {
         requireCondition(/^[A-Za-z0-9-]+$/.test(row.id), "IGAPS_CASE_ID");
         exposures.forEach(function(exposure) {
            var input = row.inputs[exposure];
            var expectedName = row.id+"-"+exposure+".f32";
            requireCondition(input && input.name === expectedName && input.bytes === 16384 &&
                             /^[a-f0-9]{64}$/.test(input.sha256), "IGAPS_INPUT_RECEIPT");
            driveScope(io.openVerifiedInput(input), function(image) {
               phases.forEach(function(phase) {
                  var dx = phase[0], dy = phase[1];
                  var name = row.id+"-"+exposure+"-px"+dx+"-py"+dy+".f32";
                  requireCondition(!names[name], "IGAPS_OUTPUT_COLLISION");
                  var output = driveScope(io.newTarget(), function(target) {
                     var count = sample(image,target,dx,dy,1);
                     requireCondition(count === 3844, "IGAPS_SAMPLE_COUNT");
                     return io.stageInterior(name,target);
                  });
                  requireCondition(output && output.name === name && output.bytes === 15376 &&
                                   /^[a-f0-9]{64}$/.test(output.sha256), "IGAPS_OUTPUT_RECEIPT");
                  names[name] = true;
                  staged.push(output);
               });
            });
         });
      });
      requireCondition(staged.length === 2660, "IGAPS_OUTPUT_COVERAGE");
      io.sealNumericalInventory({
         schema:"BKL046_IGAPS_BILINEAR_RESULT_INVENTORY_V1",
         inputManifestSha256:manifestPin,
         images:staged
      });
      return {stagedImages:staged.length,numericalInventorySealed:true};
   } catch (error) {
      try {
         io.retainFailure(error);
      } catch (retainError) {
         var combined = Error("IGAPS_FAILURE_RETENTION_FAILED");
         combined.primary = error;
         combined.retention = retainError;
         throw combined;
      }
      throw error;
   }
}
