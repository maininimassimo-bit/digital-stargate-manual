"use strict";

const {createHash} = require("node:crypto");
const {once} = require("node:events");
const PROTOCOL = "DSG_PARENT_IDENTITY_FD3_V2";
const sha = (bytes) => createHash("sha256").update(bytes).digest("hex");
const need = (condition, label) => {if (!condition) throw Error(label);};

async function startCapture({request, requestBytes, authenticateRequest, startOriginal, python,
                             startParent, readBoundRecords, collectPostExit, finalizeR4}) {
   need(typeof finalizeR4 === "function", "R4_READBACK_REQUIRED");
   need(Buffer.isBuffer(requestBytes) && Buffer.byteLength(requestBytes) <= 8192, "REQUEST_SHAPE");
   const canonical = Buffer.from(requestBytes);
   const operation = JSON.parse(canonical).operation;
   need(typeof operation === "string" && /^[a-f0-9]{32}$/.test(operation) &&
        request.operation === operation, "REQUEST_OPERATION_MISMATCH");
   const requestSha256 = sha(canonical);
   await authenticateRequest(canonical, Object.freeze(JSON.parse(canonical)), requestSha256);
   need(sha(canonical) === requestSha256, "REQUEST_BYTES_CHANGED");
   let child;
   let stream;
   let channelError;
   let owned;
   let scope;
   let archiveSha256;
   try {
      owned = await startOriginal({identityProtocol:PROTOCOL, python, milestone:"BKL-046",
         operation, start() {
            need(!child, "DUPLICATE_PARENT");
            child = startParent();
            stream = child.stdin;
            child.on("error", err => {channelError ??= err;});
            stream.on("error", err => {channelError ??= err;});
            return child;
         }});
      need(owned.child === child && owned.identity.status === "ORIGINAL_BOUND" &&
           owned.identity.pid === child.pid, "WRONG_ORIGINAL_CHILD");
      const captured = await readBoundRecords(owned.identity);
      need(Buffer.isBuffer(captured.active) && Buffer.isBuffer(captured.original) &&
           captured.active.length <= 2048 && captured.original.length <= 2048,"BOUND_EVIDENCE_SIZE");
      const active = JSON.parse(captured.active);
      const original = JSON.parse(captured.original);
      const creationFiletime = owned.identity.creationFiletime;
      // The canonical original record stores FILETIME as a JSON integer.
      // Compare the decimal token alongside the parsed PID/caller instead of losing precision in Number.
      const times = [...captured.original.toString("utf8").matchAll(/"creationFiletime"\s*:\s*([0-9]+)\s*(?=[,}])/g)];
      need(active.protocol === "DSG_PI_SERIAL_V1" && active.milestone === "BKL-046" &&
           active.operation === operation && /^[a-f0-9-]{36}$/.test(active.reservation) &&
           original.pid === child.pid && original.callerPid === owned.identity.callerPid &&
           times.length === 1 && times[0][1] === creationFiletime,"WRONG_BOUND_RECORDS");
      scope = Object.freeze({operation, reservation:active.reservation,
         requestSha256, pid:child.pid, callerPid:owned.identity.callerPid,
         creationFiletime, activeSha256:sha(captured.active), originalSha256:sha(captured.original)});
      need(!channelError && stream === child.stdin && !stream.destroyed && !stream.writableEnded &&
           child.exitCode === null && child.signalCode === null,"PARENT_CHANNEL_LOST");
      const message = Buffer.from(JSON.stringify({protocol:"BKL046_BN_PARENT_BARRIER_V1",...scope})+"\n");
      need(message.length <= 1024, "PARENT_MESSAGE_SIZE");
      const closed = once(child,"close").then(
         ([code,signal]) => ({code,signal}), error => ({error}));
      await new Promise((resolve,reject) => stream.end(message, error =>
         error || channelError ? reject(error || channelError) : resolve()));
      const exit = await closed;
      need(!exit.error && exit.code === 0 && exit.signal === null &&
           child.exitCode === 0 && child.signalCode === null, "PARENT_NOT_SUCCESSFULLY_EXITED");
      const sealed = await collectPostExit(scope,owned.identity);
      need(sealed.operation === scope.operation && sealed.reservation === scope.reservation &&
           sealed.parentPid === scope.pid && sealed.parentCreationFiletime === scope.creationFiletime &&
           sealed.requestSha256 === scope.requestSha256 && sealed.completedCaseRecords === 24 &&
           /^[0-9a-f]{64}$/.test(sealed.archiveSha256),"POSTEXIT_CUSTODY_MISMATCH");
      archiveSha256 = sealed.archiveSha256;
      const release = await owned.release();
      need(release.status === "LEASE_RELEASED","RELEASE_NOT_OBSERVED");
   } catch (error) {
      if (stream && !stream.destroyed && !stream.writableEnded)
         stream.end();
      if (owned) {
         try {
            await owned.closeWithoutRetry();
         } catch (closeError) {
            throw new AggregateError([error,closeError],error.message);
         }
      }
      if (scope) {
         try {
            error.r4Readback = await finalizeR4(scope);
         } catch (readbackError) {
            throw new AggregateError([error,readbackError],error.message);
         }
      }
      throw error;
   }
   const r4Readback = await finalizeR4(scope);
   need(r4Readback.status === "RELEASE_CONFIRMED","R4_RELEASE_READBACK_UNCONFIRMED");
   return {scope,archiveSha256,released:true,r4Readback};
}
module.exports = {startCapture};
