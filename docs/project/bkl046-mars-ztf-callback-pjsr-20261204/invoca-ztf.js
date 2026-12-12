"use strict";

// No top-level execution. Caller owns the admission, console and file custody.
function invokeZtfModel(plan, hooks) {
   var input = plan.inputXisf, output = plan.outputXisf;
   if (typeof input !== "string" || !/\.xisf$/i.test(input) ||
       typeof output !== "string" || !/\.xisf$/i.test(output) ||
       !File.exists(input) || File.exists(output))
      throw Error("MGC_CAPTURE_PATHS");
   hooks.assertAdmittedInput(plan, input);
   if (plan.atlasSha256 !== "ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19" ||
       typeof plan.atlasPath !== "string" || !plan.atlasPath.endsWith("/MARS-DR2-1.0.3-s08.xmars") ||
       JSON.stringify(plan.databaseTable) !== JSON.stringify([[plan.atlasPath]]) ||
       hooks.assertAtlasIdentity(plan, plan.atlasPath) !== true)
      throw Error("ZTF_MGC_ATLAS_UNVERIFIED");
   hooks.assertConsoleExclusive(plan);
   var p = configureReferenceModel(new MultiscaleGradientCorrection,
      input, output, plan.databaseTable, plan.step);
   hooks.assertFreshOutput(plan, output);
   hooks.assertAdmittedInput(plan, input);
   var raw, state, start, end, failed = false;
   console.flush();
   console.beginLog();
   try {
      start = hooks.mark("MGC_START");
      try {
         state = { executeGlobal: p.executeGlobal(), isValid: p.isValid };
      } catch (e) {
         // The native console bytes are the evidence. A thrown message alone has no coverage meaning.
         failed = true;
      }
   } finally {
      try { console.flush(); }
      finally { raw = console.endLog(); }
   }
   end = hooks.mark("MGC_END");
   if (!raw || !Number.isSafeInteger(raw.length) || raw.length < 1 || raw.length > 1048576)
      throw Error("MGC_CAPTURE_CONSOLE_LENGTH");
   var consoleEvidence = hooks.retainConsole(plan, raw);
   if (hooks.assertAtlasIdentity(plan, plan.atlasPath) !== true)
      throw Error("ZTF_MGC_ATLAS_CHANGED");
   hooks.assertAdmittedInput(plan, input);
   var model = null;
   var outcome = "NATIVE_CAUSE_UNPROVEN";
   if (failed || !state || typeof state.executeGlobal !== "boolean" || typeof state.isValid !== "boolean")
      outcome = "NATIVE_CALL_INCOMPLETE";
   else if (state.executeGlobal && state.isValid) {
      if (!File.exists(output))
         throw Error("MGC_CAPTURE_MODEL_MISSING");
      var hold = hooks.holdSavedModel(plan, output);
      try {
         var image = readSignedModel(output,{width:3072,height:3080});
         model = hooks.retainModelEvidence(plan,hold,{
            readWithoutNormalization:true,image:image,endOrdinal:hooks.mark("MGC_MODEL_READBACK")
         });
         outcome = "MODEL_READ_BACK";
      } finally {
         hold.close();
      }
   } else if (File.exists(output)) {
      // A failure accompanied by an output is ambiguous until the launcher inspects it.
      outcome = "UNEXPECTED_OUTPUT_ON_FAILURE";
   }
   return hooks.publishMgcEvidence(plan,{
      scope:plan.scope, startOrdinal:start,endOrdinal:end,
      nativeStatus:state || null, outcome:outcome, console:consoleEvidence,model:model
   });
}

if (typeof module !== "undefined") module.exports = {invokeZtfModel};