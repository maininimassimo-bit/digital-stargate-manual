'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {compileFunction} = require('node:vm');

const SUBJECT = 'f5c1f361c236f0af355dae5bf4d401cb35ca4623ba31752b5c407e1cd29a6766';
const AUTHORITY_PIN = '598f069787dfdeee3e8d52afd26e5bb375d8155f82648392a036869e99f2c827';
const AUTHORITY = 'O:\\BKL046-IGAPS-candidata-revisione-v6\\build-a\\authority.cjs';
const ROLES = ['trust', 'arb', 'rq', 'deployment', 'enrollment'];
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');

function openAuthority() {
  const raw = fs.readFileSync(AUTHORITY);
  assert.equal(hash(raw), AUTHORITY_PIN, 'IGAPS_PINNED_AUTHORITY_CHANGED');
  const module = {exports: {}};
  compileFunction(raw.toString('utf8'), ['require', 'module'], {filename: AUTHORITY})(require, module);
  return module.exports.prepare;
}

async function verify(records, trustPin, {root, kit}, clock = Date.now) {
  assert(/^[a-f0-9]{64}$/.test(trustPin), 'IGAPS_TRUST_PIN_REQUIRED');
  const pins = {};
  for (const role of ROLES) {
    const raw = records[role];
    assert(Buffer.isBuffer(raw) && raw.length > 0 && raw.length <= 65536,
      'IGAPS_RECORD_SIZE:' + role);
    pins[role] = hash(raw);
  }
  assert.equal(pins.trust, trustPin, 'IGAPS_ATTESTED_TRUST_PIN_MISMATCH');
  const trust = JSON.parse(records.trust);
  const supervisor = crypto.createPublicKey({
    key: Buffer.from(trust.keys.supervisor, 'base64'), type: 'spki', format: 'der',
  }).export({type: 'spki', format: 'pem'});
  const stopped = new Error('IGAPS_CHECKED_BEFORE_ENROLLMENT_CONSUMPTION');
  const unexpected = () => { throw new Error('IGAPS_PREFLIGHT_ACTION_FORBIDDEN'); };
  let binding;
  const prepare = openAuthority();
  await assert.rejects(prepare({
    authorization: {
      records, pins, expected: {host: 'DSG-SHARED', subjectSha256: SUBJECT, root, kit},
      signer: supervisor,
    },
    clock,
    consumeEnrollment(result) {
      binding = result;
      throw stopped;
    },
    requestAdmission: unexpected,
    observeOriginal: unexpected,
    storeTicket: unexpected,
  }), error => {
    if (error !== stopped) throw error;
    return true;
  });
  return {schema: 'BKL046_IGAPS_V6_RECEIPT_PREFLIGHT_V1', ...binding,
    authoritySha256: AUTHORITY_PIN, receiptSha256: pins,
    supervisorPrivateKeyRead: false, enrollmentConsumed: false,
    admissionRequested: false, pixInsightStarted: false, scientificClosures: 0};
}

function readFolder(folder) {
  return Object.fromEntries(ROLES.map(role => {
    const filename = path.join(folder, role + '.json');
    const info = fs.lstatSync(filename);
    assert(info.isFile() && !info.isSymbolicLink() && info.size > 0 && info.size <= 65536,
      'IGAPS_RECEIPT_FILE:' + role);
    return [role, fs.readFileSync(filename)];
  }));
}

async function main() {
  const [folder, digest, root, kit] = process.argv.slice(2);
  assert(process.argv.length === 6 && [folder, root, kit].every(path.isAbsolute),
    'Usage: node verifica.cjs <receipt directory> <attested trust sha256> <approved root> <approved kit>');
  assert.equal(process.env.COMPUTERNAME?.toUpperCase(), 'DSG-SHARED');
  console.log(JSON.stringify(await verify(readFolder(folder), digest, {root, kit}), null, 2));
}

module.exports = {verify, SUBJECT};
if (require.main === module) {
  main().catch(error => { console.error(error.message); process.exitCode = 1; });
}
