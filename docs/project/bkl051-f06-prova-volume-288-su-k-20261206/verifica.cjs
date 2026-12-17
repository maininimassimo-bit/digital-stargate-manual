"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { performance } = require("node:perf_hooks");

const NODE = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484";
const ROSTER = "bb0c70914abf350a5f6918fd23da53dbda730a383021027a6423949e4960331d";
const FRAME = 11895808;
const SLOTS = 288;
const TOTAL = FRAME * SLOTS;
const FREE_FLOOR = 2 ** 31;
const CHUNK = Buffer.alloc(512 * 1024);
const key = crypto.createHash("sha256").update("DSG F06 full-roster synthetic transfer, v1").digest();
const sourceRoot = "O:\\dsg-shared-r4-permanent-v3";
const targetRoot = "\\\\172.30.246.1\\DSG-K-BKL051-Permanent$\\";

function requireDirectory(name) {
  const stat = fs.lstatSync(name, { bigint: true });
  assert(stat.isDirectory() && !stat.isSymbolicLink(), "Expected an ordinary directory");
  return { dev: stat.dev.toString(), ino: stat.ino.toString(), birthtimeNs: stat.birthtimeNs.toString() };
}

function freeBytes(directory) {
  const stat = fs.statfsSync(directory, { bigint: true });
  return Number(stat.bsize * stat.bavail);
}

function hash(data) {
  return crypto.createHash("sha256").update(data).digest("hex");
}

function readRoster(filename) {
  const raw = fs.readFileSync(filename);
  assert.equal(hash(raw), ROSTER);
  const [header, ...lines] = raw.toString("utf8").replace(/^\uFEFF/, "").trimEnd().split(/\r?\n/);
  assert.equal(header.split(",").at(-1), "expectedLeaf");
  const names = lines.map((line) => line.split(",").at(-1));
  assert.equal(new Set(names).size, SLOTS);
  assert.equal(names.length, SLOTS);
  assert(names.every((name) => /^F06-S0[12]-(?:B\d{2}|Q\d{2}-P\d{2})-F\d{2}\.xisf$/.test(name)));
  const expected = new Map([["01", 144], ["02", 144]]);
  for (const [session, count] of expected) {
    assert.equal(names.filter((name) => name.startsWith(`F06-S${session}-`)).length, count);
  }
  return names;
}

function readOrCopy(source, destination) {
  const rf = fs.openSync(source, "r");
  try {
    assert.equal(fs.fstatSync(rf).size, FRAME);
    const wf = destination === undefined ? undefined : fs.openSync(destination, "wx");
    try {
      const digest = crypto.createHash("sha256");
      const block = Buffer.allocUnsafe(CHUNK.length);
      let count = 0;
      for (;;) {
        const size = fs.readSync(rf, block, 0, block.length, null);
        if (!size) break;
        if (wf !== undefined) assert.equal(fs.writeSync(wf, block, 0, size), size);
        digest.update(block.subarray(0, size));
        count += size;
      }
      assert.equal(count, FRAME);
      if (wf !== undefined) fs.fsyncSync(wf);
      return digest.digest("hex");
    } finally {
      if (wf !== undefined) fs.closeSync(wf);
    }
  } finally {
    fs.closeSync(rf);
  }
}

function generateFixture(filename, index) {
  const iv = Buffer.alloc(16);
  iv.writeBigUInt64BE(BigInt(index), 0);
  const cipher = crypto.createCipheriv("aes-256-ctr", key, iv);
  const digest = crypto.createHash("sha256");
  const file = fs.openSync(filename, "wx");
  try {
    for (let remaining = FRAME; remaining > 0; remaining -= CHUNK.length) {
      const length = Math.min(remaining, CHUNK.length);
      const data = cipher.update(CHUNK.subarray(0, length));
      assert.equal(data.length, length);
      assert.equal(fs.writeSync(file, data), length);
      digest.update(data);
    }
    assert.equal(cipher.final().length, 0);
    fs.fsyncSync(file);
  } finally {
    fs.closeSync(file);
  }
  return digest.digest("hex");
}

function leafAt(directory, slot) {
  return path.join(directory, slot + ".synthetic.bin");
}

function cleanup(root, directory, directoryIdentity, roster) {
  if (!directory) return;
  assert.equal(path.dirname(directory).toLowerCase(), path.resolve(root).toLowerCase());
  assert(path.basename(directory).startsWith(".f06-volume-test-"));
  assert.deepEqual(requireDirectory(directory), directoryIdentity);
  for (const slot of roster) {
    const leaf = leafAt(directory, slot);
    try {
      const entry = fs.lstatSync(leaf);
      assert(entry.isFile() && !entry.isSymbolicLink());
      fs.unlinkSync(leaf);
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
    }
  }
  fs.rmdirSync(directory);
}

function main() {
  assert.equal(process.env.COMPUTERNAME.toUpperCase(), "DSG-SHARED");
  assert.equal(process.version, "v24.22.3");
  assert.equal(hash(fs.readFileSync(process.execPath)), NODE);
  const [rosterPath, resultPath] = process.argv.slice(2);
  assert(rosterPath && resultPath);
  const roster = readRoster(rosterPath);
  const sourceIdentity = requireDirectory(sourceRoot);
  const targetIdentity = requireDirectory(targetRoot);
  assert.notEqual(sourceIdentity.dev, targetIdentity.dev);
  const initialFreeO = freeBytes(sourceRoot);
  assert(initialFreeO >= TOTAL + FREE_FLOOR, "Insufficient measured O volume margin for this fixture");
  let sourceDirectory;
  let targetDirectory;
  let sourceDirectoryIdentity;
  let targetDirectoryIdentity;
  let sourceAtFull;
  let minFreeO = initialFreeO;
  const records = [];
  const timingMs = {};
  const time = (phase, action) => {
    const started = performance.now();
    action();
    timingMs[phase] = Math.round(performance.now()-started);
  };
  try {
    sourceDirectory = fs.mkdtempSync(path.join(sourceRoot, ".f06-volume-test-"));
    sourceDirectoryIdentity = requireDirectory(sourceDirectory);
    targetDirectory = fs.mkdtempSync(path.join(targetRoot, ".f06-volume-test-"));
    targetDirectoryIdentity = requireDirectory(targetDirectory);
    time("createSyncAndCloseSource", () => {
      for (const [index, slot] of roster.entries()) {
        const digest = generateFixture(leafAt(sourceDirectory, slot), index);
        records.push({ slot, bytes: FRAME, sha256: digest });
        if ((index+1) % 24 === 0) {
          minFreeO = Math.min(minFreeO, freeBytes(sourceRoot));
          assert(minFreeO >= FREE_FLOOR, "Measured fixture margin fell below 2 GiB");
        }
      }
      assert.equal(new Set(records.map((row) => row.sha256)).size, SLOTS);
      sourceAtFull = freeBytes(sourceRoot);
    });
    console.error("F06_SOURCE_288_READY");
    time("copySyncReadSourceAndCloseDestination", () => {
      for (const {slot, sha256} of records) {
        const src = leafAt(sourceDirectory, slot);
        const dst = leafAt(targetDirectory, slot);
        assert.equal(readOrCopy(src,dst), sha256);
      }
    });
    console.error("F06_COPY_288_READY");
    time("reopenAndVerifyAllDestinations", () => {
      for (const {slot, sha256} of records) {
        const dst = leafAt(targetDirectory, slot);
        assert.throws(() => { const fd = fs.openSync(dst,"wx"); fs.closeSync(fd); }, {code:"EEXIST"});
        assert.equal(readOrCopy(dst), sha256);
      }
    });
    assert.equal(fs.readdirSync(sourceDirectory).length, SLOTS);
    assert.equal(fs.readdirSync(targetDirectory).length, SLOTS);
    assert.deepEqual(requireDirectory(sourceRoot), sourceIdentity);
    assert.deepEqual(requireDirectory(targetRoot), targetIdentity);
  } finally {
    try { cleanup(targetRoot, targetDirectory, targetDirectoryIdentity, roster); }
    finally { cleanup(sourceRoot, sourceDirectory, sourceDirectoryIdentity, roster); }
  }
  fs.writeFileSync(resultPath, JSON.stringify({
    schema: "BKL051_F06_PINNED_NODE_FULL_ROSTER_SYNTHETIC_K_COPY_V1",
    node: process.version, rosterSha256: ROSTER, sourceIdentity, targetIdentity, distinctVolumes: true,
    slots: records.length, bytesPerSyntheticFile: FRAME, totalBytesEachVolume: TOTAL,
    sourceCopiesAndDestinationCopiesConcurrentlyPresent: true, sourceStagedFreeBytesBefore: initialFreeO,
    sourceStagedFreeBytesAtFullRoster: sourceAtFull, minObservedSourceFreeBytes: minFreeO,
    sourceFreeAfterCleanup: freeBytes(sourceRoot), timingsMs: timingMs,
    duplicateOpenRefusedCount: records.length, destinationFilesReopenedAndMatched: records.length,
    temporaryObjectsRemoved: true, syntheticPayload: true, candidateAcquisitionProcessUsed: false,
    transportLogVolumeIncluded: false, actualCameraConfigurationTested: false,
    physicalCapturePerformed: false, productionQualified: false, admissionRequested: false, records,
  }, null, 2)+"\n", {flag:"wx",encoding:"utf8"});
  console.log(`F06_STORAGE_FIXTURE_OK ${records.length} ${TOTAL}`);
}

main();
