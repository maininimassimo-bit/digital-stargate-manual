'use strict';

const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {createHash} = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {readSignedExit} = require('./exit_receipt.cjs');

const sha = raw => createHash('sha256').update(raw).digest('hex');

function verifyHandoff({runtime, publicKey, contextBytes, signedExit, archivePath, failurePresent}) {
  const {python, pythonSha256, entry, entrySha256, modules, oracle, manifest} = runtime;
  assert([python,entry,modules,oracle,manifest,archivePath].every(p=>path.isAbsolute(p)),
    'IGAPS_APPOST_HANDOFF_PATH');
  assert(failurePresent===false && Buffer.isBuffer(contextBytes) && contextBytes.length<=8192,
    'IGAPS_APPOST_HANDOFF_FAILURE');
  const envelope = readSignedExit(signedExit,publicKey,contextBytes);
  const context = JSON.parse(contextBytes);
  const terminal = JSON.parse(envelope.bytes);
  assert(context.schema==='BKL046_IGAPS_APERTURE_POSTEXIT_CONTEXT_V1'&&
    context.pixInsightSha256==='76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
    'IGAPS_APPOST_HANDOFF_CONTEXT');
  assert(terminal.exit.normalClose===true && terminal.exit.sameHandle===true && terminal.exit.code===0 &&
    terminal.reservationStillHeld===true && terminal.originalParentStillOwned===true &&
    terminal.activeSha256===context.activeSha256 && terminal.originalSha256===context.originalSha256 &&
    terminal.sealSha256===context.sealSha256 &&
    ['pid','creationFiletime','sessionId','windowId'].every(k=>terminal.exit[k]===context.process[k]),
    'IGAPS_APPOST_HANDOFF_EXIT');
  const dates=[context.startedUtc,terminal.sealedUtc,terminal.exit.closedUtc,terminal.exit.exitedUtc,
    terminal.observedUtc].map(Date.parse);
  assert(dates.every((v,i)=>Number.isFinite(v)&&(!i||dates[i-1]<=v)),'IGAPS_APPOST_HANDOFF_TIMELINE');
  assert(sha(fs.readFileSync(python))===pythonSha256 && sha(fs.readFileSync(entry))===entrySha256,
    'IGAPS_APPOST_HANDOFF_RUNTIME_PIN');
  const report=JSON.parse(execFileSync(python,['-I','-S','-B',entry,'replay',modules,oracle,manifest,archivePath],{
    input:JSON.stringify({context,archiveSha256:terminal.archiveSha256,archiveBytes:terminal.archiveBytes}),
    windowsHide:true,timeout:120000,maxBuffer:16384}));
  assert(report.schema==='BKL046_IGAPS_APERTURE_ARCHIVE_REPLAY_V1'&&report.verifiedCases===562&&
    report.comparedApertures===1124&&report.releaseAuthorized===false&&report.scientificClosure===false&&
    report.archiveSha256===terminal.archiveSha256&&report.sealSha256===context.sealSha256&&
    report.requestId===context.requestId&&report.reservation===context.reservation,
    'IGAPS_APPOST_HANDOFF_REPORT');
  return {requestId:context.requestId,reservation:context.reservation,archivePath,
    originalParent:context.originalParent,authenticatedNativeExit:true,failurePresent:false,
    numeric:{...report,contextSha256:sha(contextBytes),envelopeSha256:envelope.sha256}};
}
module.exports = {verifyHandoff};
