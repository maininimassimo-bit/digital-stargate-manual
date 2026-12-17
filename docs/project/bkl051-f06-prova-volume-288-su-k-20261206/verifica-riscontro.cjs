"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");

const [rosterPath, resultPath] = process.argv.slice(2);
const roster = fs.readFileSync(rosterPath);
const rosterSha256 = crypto.createHash("sha256").update(roster).digest("hex");
assert.equal(rosterSha256, "bb0c70914abf350a5f6918fd23da53dbda730a383021027a6423949e4960331d");

const evidence = JSON.parse(fs.readFileSync(resultPath, "utf8"));
assert.equal(evidence.schema, "BKL051_F06_PINNED_NODE_FULL_ROSTER_SYNTHETIC_K_COPY_V1");
assert.equal(evidence.rosterSha256, rosterSha256);
const entries = roster.toString("utf8").replace(/^\uFEFF/, "").trimEnd().split(/\r?\n/).slice(1);
const files = entries.map((row) => row.slice(row.lastIndexOf(",") + 1));
assert.deepEqual(files, evidence.records.map((frame) => frame.slot));
const expected = 11895808;
assert.equal(files.length, 288);
assert.equal(evidence.records.length, 288);
assert.equal(evidence.duplicateOpenRefusedCount, 288);
assert.equal(evidence.destinationFilesReopenedAndMatched, 288);
assert.equal(evidence.totalBytesEachVolume, files.length * expected);
assert(evidence.sourceCopiesAndDestinationCopiesConcurrentlyPresent && evidence.temporaryObjectsRemoved);
assert.notEqual(evidence.sourceIdentity.dev, evidence.targetIdentity.dev);
assert(evidence.minObservedSourceFreeBytes >= 2 ** 31);
assert(evidence.syntheticPayload && !evidence.candidateAcquisitionProcessUsed &&
       !evidence.physicalCapturePerformed && !evidence.productionQualified && !evidence.admissionRequested);

const size = 1000003;
const zeroes = Buffer.alloc(size);
const key = crypto.createHash("sha256").update("DSG F06 full-roster synthetic transfer, v1").digest();
for (const [index, frame] of evidence.records.entries()) {
  const nonce = Buffer.alloc(16);
  nonce.writeBigUInt64BE(BigInt(index));
  const engine = crypto.createCipheriv("aes-256-ctr", key, nonce);
  const digest = crypto.createHash("sha256");
  for (let offset = 0; offset < expected; offset += size) {
    digest.update(engine.update(zeroes.subarray(0, Math.min(expected-offset,size))));
  }
  assert.equal(engine.final().length, 0);
  assert.equal(frame.bytes, expected);
  assert.equal(frame.sha256, digest.digest("hex"));
}
assert.equal(new Set(evidence.records.map((frame) => frame.sha256)).size, files.length);
console.log(JSON.stringify({schema:"BKL051_F06_FULL_ROSTER_FIXTURE_RECEIPT_VERIFIED_V1", rederivedSyntheticDigests:files.length,
  rosterSha256, bytesPerSyntheticFile:expected, physicalTransportReexecuted:false, nativeAdmission:false}));
