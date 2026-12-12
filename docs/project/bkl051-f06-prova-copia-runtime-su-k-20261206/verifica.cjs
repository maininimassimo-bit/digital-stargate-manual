"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");

const bytes = 11895808;
const block = Buffer.alloc(1048576);
for (let i = 0; i < block.length; i++) block[i] = (109 * i + (i >>> 8)) & 255;

function identity(name) {
  const stat = fs.lstatSync(name, { bigint: true });
  assert(stat.isDirectory() && !stat.isSymbolicLink(), "Expected an ordinary directory");
  return { dev: stat.dev.toString(), ino: stat.ino.toString(), birthtimeNs: stat.birthtimeNs.toString() };
}

function readDigest(name) {
  const handle = fs.openSync(name, "r");
  try {
    assert.equal(fs.fstatSync(handle).size, bytes);
    const digest = crypto.createHash("sha256");
    const buffer = Buffer.alloc(block.length);
    let count = 0;
    for (;;) {
      const n = fs.readSync(handle, buffer, 0, buffer.length, null);
      if (n === 0) break;
      digest.update(buffer.subarray(0, n));
      count += n;
    }
    assert.equal(count, bytes);
    return digest.digest("hex");
  } finally {
    fs.closeSync(handle);
  }
}

function createSource(name) {
  const fd = fs.openSync(name, "wx");
  try {
    const digest = crypto.createHash("sha256");
    for (let remaining = bytes; remaining > 0; remaining -= block.length) {
      const size = Math.min(remaining, block.length);
      assert.equal(fs.writeSync(fd, block, 0, size), size);
      digest.update(block.subarray(0, size));
    }
    fs.fsyncSync(fd);
    return digest.digest("hex");
  } finally {
    fs.closeSync(fd);
  }
}

function copy(source, destination) {
  const rf = fs.openSync(source, "r");
  try {
    const wf = fs.openSync(destination, "wx");
    try {
      const buffer = Buffer.alloc(block.length);
      let count = 0;
      for (;;) {
        const size = fs.readSync(rf, buffer, 0, buffer.length, null);
        if (size === 0) break;
        assert.equal(fs.writeSync(wf, buffer, 0, size), size);
        count += size;
      }
      assert.equal(count, bytes);
      fs.fsyncSync(wf);
    } finally {
      fs.closeSync(wf);
    }
  } finally {
    fs.closeSync(rf);
  }
}

function clean(folder, leaf) {
  if (!folder) return;
  if (fs.existsSync(leaf)) fs.unlinkSync(leaf);
  fs.rmdirSync(folder);
}

function main() {
  const sourceRoot = "O:\\dsg-shared-r4-permanent-v3";
  const targetRoot = "\\\\172.30.246.1\\DSG-K-BKL051-Permanent$\\";
  assert.equal(process.env.COMPUTERNAME.toUpperCase(), "DSG-SHARED");
  const sourceIdentity = identity(sourceRoot);
  const targetIdentity = identity(targetRoot);
  assert.notEqual(sourceIdentity.dev, targetIdentity.dev);
  let sourceDirectory;
  let targetDirectory;
  let source;
  let target;
  let digest;
  try {
    sourceDirectory = fs.mkdtempSync(path.join(sourceRoot, ".f06-test-"));
    source = path.join(sourceDirectory, "fixture.bin");
    targetDirectory = fs.mkdtempSync(path.join(targetRoot, ".f06-test-"));
    target = path.join(targetDirectory, "fixture.bin");
    digest = createSource(source);
    copy(source, target);
    assert.equal(readDigest(source), digest);
    assert.equal(readDigest(target), digest);
    assert.throws(() => copy(source, target), { code: "EEXIST" });
    assert.equal(readDigest(target), digest);
    assert.deepEqual(identity(sourceRoot), sourceIdentity);
    assert.deepEqual(identity(targetRoot), targetIdentity);
  } finally {
    try {
      clean(targetDirectory, target);
    } finally {
      clean(sourceDirectory, source);
    }
  }
  console.log(JSON.stringify({
    schema: "BKL051_F06_PINNED_NODE_O_TO_K_WRITE_READBACK_V1",
    node: process.version, fileBytes: bytes, syntheticPayloadSha256: digest,
    sourceIdentity, targetIdentity, distinctVolumes: true,
    sourceFsyncAndReopened: true, destinationFsyncAndReopened: true, duplicateWriteRefused: true,
    temporaryObjectsRemoved: true, candidateEntryExecuted: false,
    physicalCapturePerformed: false, productionQualified: false, admissionRequested: false
  }));
}

main();
