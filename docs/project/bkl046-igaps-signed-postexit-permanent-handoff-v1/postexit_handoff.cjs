'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const {readSignedExit}=require('./exit_receipt.cjs');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');

function verifyHandoff({runtime,publicKey,contextBytes,signedExit,archivePath,failurePresent}) {
  for (const item of [runtime.python,runtime.entry,runtime.deps,runtime.post,runtime.compare,
                      runtime.kit,archivePath]) assert(path.isAbsolute(item),'IGAPS_HANDOFF_PATH');
  assert.equal(sha(fs.readFileSync(runtime.entry)),runtime.entrySha256,'IGAPS_HANDOFF_ENTRY_PIN');
  assert.equal(sha(fs.readFileSync(runtime.python)),runtime.pythonSha256,'IGAPS_HANDOFF_PYTHON_PIN');
  assert(Buffer.isBuffer(contextBytes)&&contextBytes.length>0&&contextBytes.length<=8192&&
    failurePresent===false,'IGAPS_HANDOFF_CONTEXT');
  const contextSha256=sha(contextBytes);
  const envelope=readSignedExit(signedExit,publicKey,contextBytes);
  const packet={contextBase64:contextBytes.toString('base64'),contextSha256,
                envelopeBase64:envelope.bytes.toString('base64'),envelopeSha256:envelope.sha256,
                failurePresent:false};
  const report=JSON.parse(execFileSync(runtime.python,['-I','-S','-B',runtime.entry,
    runtime.deps,runtime.post,runtime.compare,runtime.kit,archivePath],{
    input:JSON.stringify(packet),windowsHide:true,timeout:120000,maxBuffer:32768}));
  const context=JSON.parse(contextBytes);
  const terminal=JSON.parse(envelope.bytes);
  assert(report.schema==='BKL046_IGAPS_POSTEXIT_EVIDENCE_V1'&&report.contextSha256===contextSha256&&
    report.envelopeSha256===envelope.sha256&&report.archiveSha256===terminal.archiveSha256&&
    report.requestId===context.requestId&&report.reservation===context.reservation&&
    report.releaseAuthorized===false,'IGAPS_HANDOFF_VERIFIER_BINDING');
  return {requestId:context.requestId,reservation:context.reservation,
    originalParent:context.originalParent,authenticatedNativeExit:true,failurePresent:false,
    archivePath,numeric:report};
}
module.exports={verifyHandoff};
