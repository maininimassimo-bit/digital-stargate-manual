"use strict";

// The original Win32 pipe and the live-admission guard are supplied by the launcher.
function bindDifferentialPipe(plan, wire, hashAscii, assertLive, frameFor, inputPins) {
   var arms = ["original", "gradientOnly", "gradientAndSources"];
   var hex = /^[0-9a-f]{64}$/;
   var run = Object.freeze(Object.assign({}, plan.scope, {nonce: plan.nonce, descriptorSha256: plan.descriptorSha256}));
   var invocations = arms.map(function(arm) { return plan.stages[arm].invocation; });
   var pins = Object.freeze(Object.assign({}, inputPins));
   var sequence = 1, phase = "spfc", productPin = null, pending = null, prior = null, accepted = null;
   function need(value, reason) { if (!value) throw Error(reason); }
   function canonical(record) {
      return JSON.stringify(Object.fromEntries(Object.keys(record).sort().map(function(key) { return [key, record[key]]; })));
   }
   function scope() {
      return {operation: run.operation, reservation: run.reservation, request: run.request, session: run.session,
              field: "Orion", arm: arms[sequence-1], invocation: invocations[sequence-1]};
   }
   function sameScope(wanted, actual) {
      return actual && Object.keys(wanted).every(function(key) { return wanted[key] === actual[key]; });
   }
   function live() {
      need(assertLive(scope(), sequence) === true, "DECAM_DIFFERENTIAL_PIPE_ADMISSION");
   }
   function send(text) {
      live();
      wire.send(text);
   }
   function receive() {
      live();
      var raw = wire.receiveAcceptance();
      live();
      need(typeof raw === "string" && /^[\x20-\x7e]{1,2048}$/.test(raw), "DECAM_DIFFERENTIAL_PIPE_ACK");
      return raw;
   }
   function verifySpfc(slot, n, product, custody, size) {
      var wanted = scope();
      need(phase === "spfc" && n === sequence && sameScope(wanted, slot) && product.arm === wanted.arm &&
           product.field === "Orion" && product.inputFitsSha256 === pins[wanted.arm] &&
           custody && typeof custody.sha256 === "string" && hex.test(custody.sha256) &&
           Number.isSafeInteger(size) && size > 0 && size <= 80*1024*1024, "DECAM_DIFFERENTIAL_PIPE_SPFC_SCOPE");
      phase = "fenced";
      var claim = canonical(Object.assign({}, run, wanted, {
         schema: "BKL046_DECAM_DIFFERENTIAL_SPFC_REQUEST_V1", sequence: sequence,
         byteLength: size, xisfSha256: custody.sha256
      }));
      send(claim);
      var packet = JSON.parse(receive());
      var proof = packet.proof;
      need(Object.keys(packet).sort().join(",") === "claimSha256,proof,schema" &&
           packet.schema === "BKL046_DECAM_DIFFERENTIAL_SPFC_PROOF_V1" && packet.claimSha256 === hashAscii(claim) &&
           proof && proof.arm === wanted.arm && proof.field === wanted.field && proof.xisfSha256 === custody.sha256 &&
           proof.inputFitsSha256 === pins[wanted.arm] && proof.samplesCompared === 8376324 &&
           proof.pixelValuesEqual === true && proof.wcsKeywordSamples === 1089 &&
           Number.isFinite(proof.wcsKeywordMaximumArcsec) && proof.wcsKeywordMaximumArcsec >= 0 &&
           proof.wcsKeywordMaximumArcsec <= 1e-6, "DECAM_DIFFERENTIAL_PIPE_SPFC_PROOF");
      productPin = custody.sha256;
      phase = "publication";
      return Object.freeze(proof);
   }
   function publishReply(n, text, replySha) {
      var wanted = scope();
      need(phase === "publication" && n === sequence && typeof text === "string" &&
           /^[\x20-\x7e]{1,65536}$/.test(text) && typeof replySha === "string" &&
           hex.test(replySha) && hashAscii(text) === replySha, "DECAM_DIFFERENTIAL_PIPE_PUBLICATION");
      phase = "fenced";
      var reply = JSON.parse(text);
      need(reply.schema === "BKL046_DECAM_DIFFERENTIAL_REPLY_V1" && reply.sequence === sequence &&
           canonical(reply.scope) === canonical(wanted) && reply.nonce === run.nonce &&
           reply.descriptorSha256 === run.descriptorSha256 && typeof reply.requestSha256 === "string" &&
           hex.test(reply.requestSha256) && reply.artifacts.calibratedImage.sha256 === productPin,
           "DECAM_DIFFERENTIAL_PIPE_PUBLICATION_SCOPE");
      send(canonical(Object.assign({}, run, wanted, {
         schema: "BKL046_DECAM_DIFFERENTIAL_REPLY_UPLOAD_V1", sequence: sequence,
         requestSha256: reply.requestSha256, byteLength: text.length, replySha256: replySha
      })));
      for (var start = 0; start < text.length; start += 2048) send(text.slice(start, start+2048));
      var ack = {schema: "BKL046_DECAM_DIFFERENTIAL_REPLY_PUBLISHED_V1", arm: wanted.arm,
                 sequence: sequence, replySha256: replySha};
      need(receive() === canonical(ack), "DECAM_DIFFERENTIAL_PIPE_PUBLICATION_ACK");
      pending = Object.freeze(ack);
      phase = "frame";
      return pending;
   }
   function verifyPublication(text, ack) {
      return phase === "frame" && ack === pending && hashAscii(text) === pending.replySha256;
   }
   function sendFrame(text) {
      need(phase === "frame" && text === frameFor(run, scope(), sequence, productPin, pending.replySha256),
           "DECAM_DIFFERENTIAL_PIPE_OUTPUT_FRAME");
      phase = "fenced";
      prior = pending;
      send(text);
      pending = null;
      productPin = null;
      ++sequence;
      phase = sequence > arms.length ? "complete" : "acceptance";
      return true;
   }
   function readAcceptance(expected) {
      need(phase === "acceptance", "DECAM_DIFFERENTIAL_PIPE_ACCEPTANCE_ORDER");
      phase = "fenced";
      var wanted = Object.assign({}, run, {arm: prior.arm, sequence: sequence-1, replySha256: prior.replySha256,
         nextArm: arms[sequence-1], nextSequence: sequence, decision: "MODEL_REVIEWED"});
      var raw = receive();
      need(raw === canonical(wanted) && raw === canonical(expected), "DECAM_DIFFERENTIAL_PIPE_ACCEPTANCE_BINDING");
      accepted = Object.freeze(JSON.parse(raw));
      phase = "acceptance-read";
      return accepted;
   }
   function verifyAcceptance(packet, expected) {
      if (phase !== "acceptance-read" || packet !== accepted || canonical(packet) !== canonical(expected)) return false;
      phase = "spfc";
      return true;
   }
   return {verifySpfc: verifySpfc, publishReply: publishReply, verifyPublication: verifyPublication,
           sendFrame: sendFrame, readAcceptance: readAcceptance, verifyAcceptance: verifyAcceptance};
}

if (typeof module !== "undefined") module.exports = {bindDifferentialPipe};
