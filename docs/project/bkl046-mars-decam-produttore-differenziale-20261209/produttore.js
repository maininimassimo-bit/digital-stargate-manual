"use strict";

// The admitted launcher supplies the request, custody and publication operations.
var differentialPins = Object.freeze({
   original: "bc354fee58fc6a7841f01ef3cba34c4452d41678d3262acdf47e856e923548d1",
   gradientOnly: "65c94c5a8f71b30212690ead890711f3a855b4ebf50f17d0881d8ca6bd3bf1d6",
   gradientAndSources: "4a0aa48062c14600c7b28e4e2d32fb546f303b3779a32b7434b5d8d3f6d4a208"
});
var differentialArms = Object.freeze(["original", "gradientOnly", "gradientAndSources"]);

function decamSha(value) {
   return typeof value === "string" && /^[0-9a-f]{64}$/.test(value);
}

function asciiJson(value) {
   return JSON.stringify(value).replace(/[\u007f-\uffff]/g, function(character) {
      return "\\u" + ("000" + character.charCodeAt(0).toString(16)).slice(-4);
   });
}

function orderedRecord(value) {
   var result = {};
   Object.keys(value).sort().forEach(function(key) { result[key] = value[key]; });
   return result;
}

function differentialFrame(run, slot, sequence, calibratedSha256, replySha256) {
   if (slot.field !== "Orion" || differentialArms[sequence-1] !== slot.arm ||
       !decamSha(calibratedSha256) || !decamSha(replySha256))
      throw Error("DECAM_DIFFERENTIAL_FRAME");
   return asciiJson(orderedRecord(Object.assign({}, run, {
      schema: "BKL046_DECAM_DIFFERENTIAL_OUTPUT_FRAME_V1",
      field: slot.field, arm: slot.arm, invocation: slot.invocation, sequence: sequence,
      inputFitsSha256: differentialPins[slot.arm], calibratedSha256: calibratedSha256,
      replySha256: replySha256
   })));
}

function createDifferentialProducer(plan, operations) {
   var run = Object.freeze({
      operation: plan.scope.operation, request: plan.scope.request, reservation: plan.scope.reservation,
      session: plan.scope.session, descriptorSha256: plan.descriptorSha256, nonce: plan.nonce
   });
   function token(value) { return typeof value === "string" && /^[A-Za-z0-9._:-]{1,200}$/.test(value); }
   if (![run.operation, run.request, run.reservation].every(token) ||
       !Number.isSafeInteger(run.session) || run.session < 1 ||
       !decamSha(run.descriptorSha256) || typeof run.nonce !== "string" || !/^[0-9a-f]{32}$/.test(run.nonce) ||
       Object.keys(plan.stages).sort().join(",") !== differentialArms.slice().sort().join(","))
      throw Error("DECAM_DIFFERENTIAL_PLAN");
   var stages = differentialArms.map(function(arm) {
      var cfg = JSON.parse(JSON.stringify(plan.stages[arm]));
      if (!token(cfg.invocation) || cfg.spfc.field !== "Orion" || cfg.spfc.arm !== arm ||
          cfg.spfc.inputFitsSha256 !== differentialPins[arm] || cfg.spfc.outputXisf !== cfg.mgc.inputXisf ||
          [cfg.spfc.inputFits, cfg.spfc.outputXisf, cfg.mgc.outputXisf].some(function(item) {
             return typeof item !== "string" || !item;
          }))
         throw Error("DECAM_DIFFERENTIAL_STAGE");
      cfg.scope = Object.freeze(orderedRecord({
         arm: arm, field: "Orion", invocation: cfg.invocation, operation: run.operation,
         request: run.request, reservation: run.reservation, session: run.session
      }));
      return cfg;
   });
   var outputs = [].concat.apply([], stages.map(function(row) { return [row.spfc.outputXisf, row.mgc.outputXisf]; }));
   var pathKey = function(value) { return value.replace(/\\/g, "/").toLowerCase(); };
   if (new Set(stages.map(function(row) { return row.invocation; })).size !== stages.length ||
       new Set(outputs.map(pathKey)).size !== outputs.length ||
       stages.some(function(row) { return outputs.map(pathKey).indexOf(pathKey(row.spfc.inputFits)) !== -1; }))
      throw Error("DECAM_DIFFERENTIAL_PLAN_OUTPUTS");
   var assertGaia = createDecamGaiaGuard(plan.gaiaPaths.slice(), typeof Gaia === "undefined" ? null : Gaia);
   var index = 0, fenced = false, previous = null;

   function advance() {
      if (fenced || index >= stages.length)
         throw Error("DECAM_DIFFERENTIAL_CONSUMED");
      fenced = true;
      var stage = stages[index], scope = stage.scope, sequence = index+1;
      if (index !== 0) {
         if (previous === null || previous.outcome !== "MODEL_READ_BACK")
            throw Error("DECAM_DIFFERENTIAL_MODEL_REQUIRED");
         var expected = Object.freeze(Object.assign({}, run, {
            arm: previous.arm, sequence: sequence-1, replySha256: previous.replySha256,
            nextArm: scope.arm, nextSequence: sequence, decision: "MODEL_REVIEWED"
         }));
         var acceptance = operations.readAcceptance(expected);
         if (!acceptance || asciiJson(orderedRecord(acceptance)) !== asciiJson(orderedRecord(expected)) ||
             operations.verifyAcceptance(acceptance, expected) !== true)
            throw Error("DECAM_DIFFERENTIAL_PARENT_ACCEPTANCE");
      }

      var wire = operations.readRequest(sequence, 65536);
      var request = asciiJson(orderedRecord({
         descriptorSha256: run.descriptorSha256, nonce: run.nonce, schema: "BKL046_DECAM_DIFFERENTIAL_REQUEST_V1",
         scope: scope, sequence: sequence
      }));
      if (!wire || wire.text !== request || !decamSha(wire.sha256) || operations.hashAscii(request) !== wire.sha256)
         throw Error("DECAM_DIFFERENTIAL_REQUEST");
      function live() {
         if (operations.verifyRequest(scope, sequence, wire.sha256) !== true)
            throw Error("DECAM_DIFFERENTIAL_ADMISSION");
      }
      live();
      assertGaia();
      live();
      var capture = captureDecamSpfc(stage.spfc, operations.spfcHooks(scope, sequence));
      assertGaia();
      var ready = operations.holdCalibration(scope, sequence, capture);
      live();
      var proof = ready && ready.formatReadback;
      if (!proof || ready.path !== stage.mgc.inputXisf || !decamSha(ready.xisfSha256) ||
          proof.field !== scope.field || proof.arm !== scope.arm ||
          proof.inputFitsSha256 !== differentialPins[scope.arm] || proof.xisfSha256 !== ready.xisfSha256 ||
          proof.samplesCompared !== 8376324 || proof.wcsKeywordSamples !== 1089 || proof.pixelValuesEqual !== true)
         throw Error("DECAM_DIFFERENTIAL_SPFC_CUSTODY");
      var mgc = invokeDecamModel(Object.assign({}, stage.mgc, {scope: scope}), operations.mgcHooks(scope, sequence, ready));
      live();
      var frozen = operations.freezeEvidence(scope, sequence, ready, mgc);
      var evidence = frozen.evidence, artifacts = frozen.artifacts;
      function sameScope(other) {
         return other && Object.keys(scope).every(function(key) { return other[key] === scope[key]; });
      }
      if (!sameScope(evidence.record.scope) || !sameScope(mgc.scope) ||
          evidence.record.scope.calibratedImageSha256 !== ready.xisfSha256 ||
          artifacts.calibratedImage.sha256 !== ready.xisfSha256 ||
          artifacts.calibration.sha256 !== evidence.record.scope.spfcReceiptSha256 ||
          artifacts.console.sha256 !== evidence.record.consoleSha256 ||
          evidence.nativeOutcome !== mgc.outcome || evidence.record.startOrdinal !== mgc.startOrdinal ||
          evidence.record.endOrdinal !== mgc.endOrdinal || !evidence.formatReadback ||
          evidence.formatReadback.arm !== scope.arm || evidence.formatReadback.xisfSha256 !== ready.xisfSha256 ||
          (mgc.outcome === "MODEL_READ_BACK" && (!artifacts.model || !evidence.modelReadback ||
           evidence.modelReadback.readWithoutNormalization !== true ||
           !Number.isSafeInteger(evidence.modelReadback.endOrdinal) || evidence.modelReadback.endOrdinal <= mgc.endOrdinal ||
           artifacts.model.sha256 !== evidence.modelReadback.modelSha256)))
         throw Error("DECAM_DIFFERENTIAL_EVIDENCE");

      var reply = asciiJson({
         schema: "BKL046_DECAM_DIFFERENTIAL_REPLY_V1", scope: scope, nonce: run.nonce,
         descriptorSha256: run.descriptorSha256, sequence: sequence, requestSha256: wire.sha256,
         artifacts: artifacts, evidence: evidence
      });
      var replySha = operations.hashAscii(reply);
      if (!decamSha(replySha) || reply.length < 1 || reply.length > 65536)
         throw Error("DECAM_DIFFERENTIAL_REPLY");
      live();
      var ack = operations.publishReply(sequence, reply, replySha);
      if (!ack || ack.sequence !== sequence || ack.arm !== scope.arm || ack.replySha256 !== replySha ||
          operations.verifyPublication(reply, ack) !== true)
         throw Error("DECAM_DIFFERENTIAL_PUBLICATION_UNCERTAIN");
      live();
      if (operations.sendFrame(differentialFrame(run, scope, sequence, ready.xisfSha256, replySha)) !== true)
         throw Error("DECAM_DIFFERENTIAL_SEND_UNCERTAIN");
      previous = {arm: scope.arm, outcome: mgc.outcome, replySha256: replySha};
      ++index;
      fenced = false;
      return mgc.outcome;
   }
   return {advance: advance};
}

if (typeof module !== "undefined") module.exports = {createDifferentialProducer, differentialFrame, differentialPins};
