'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const {verify, SUBJECT} = require('./verifica.cjs');

const scope = 'BKL046_IGAPS_COMPLETE_VM_LAUNCHER';
const operation = 'BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001';
const host = 'DSG-SHARED';
const paths = {root: 'O:\\fixture-igaps\\root', kit: 'O:\\fixture-igaps\\kit'};
const requestId = '649cace1-3343-4c89-8867-56af16c5a219';
const now = 1760000000000;
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const json = value => Buffer.from(JSON.stringify(value));

function fixture() {
  const keys = Object.fromEntries(['arb', 'rq', 'deployment', 'enrollment', 'supervisor']
    .map(role => [role, crypto.generateKeyPairSync('ed25519')]));
  const publicKeys = Object.fromEntries(Object.entries(keys).map(([role, key]) => [
    role, key.publicKey.export({type: 'spki', format: 'der'}).toString('base64'),
  ]));
  const receipt = (role, schema, fields = {}) => {
    const body = json({schema, scope, operation, subjectSha256: SUBJECT, decision: 'APPROVED', ...fields});
    return json({bodyBase64: body.toString('base64'),
      signature: crypto.sign(null, body, keys[role].privateKey).toString('base64')});
  };
  const trust = json({schema: 'BKL046_IGAPS_COMPLETE_ROLE_TRUST_V1', scope,
    subjectSha256: SUBJECT, keys: publicKeys});
  const arb = receipt('arb', 'BKL046_IGAPS_ARB_APPROVAL_V1');
  const rq = receipt('rq', 'BKL046_IGAPS_RQ_APPROVAL_V1', {arbSha256: hash(arb)});
  const deployment = receipt('deployment', 'BKL046_IGAPS_DEPLOYMENT_APPROVAL_V1', {
    ...paths, host, arbSha256: hash(arb), rqSha256: hash(rq),
    r4ManifestSha256: '61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    inputManifestSha256: 'cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9',
  });
  const enrollment = receipt('enrollment', 'BKL046_IGAPS_ENROLLMENT_V1', {
    host, requestId, supervisorPublic: publicKeys.supervisor,
    issuedMs: now - 1000, expiresMs: now + 1000, deploymentSha256: hash(deployment),
  });
  return {trust, arb, rq, deployment, enrollment};
}

async function main() {
  const records = fixture();
  const trustPin = hash(records.trust);
  const clock = () => now;
  const checked = await verify(records, trustPin, paths, clock);
  assert.equal(checked.requestId, requestId);
  assert.equal(checked.subjectSha256, SUBJECT);
  assert.equal(checked.supervisorPrivateKeyRead, false);
  assert.equal(checked.enrollmentConsumed, false);
  assert.equal(checked.admissionRequested, false);
  await assert.rejects(verify(fixture(), trustPin, paths, clock), /IGAPS_ATTESTED_TRUST_PIN_MISMATCH/);
  await assert.rejects(verify({...records, arb: fixture().arb}, trustPin, paths, clock),
    /IGAPS_AUTHORITY_SIGNATURE:arb/);
  await assert.rejects(verify(records, trustPin, {...paths, kit: 'O:\\other-kit'}, clock),
    /IGAPS_AUTHORITY_DEPLOYMENT_BINDING/);
  await assert.rejects(verify(records, trustPin, paths, () => now + 1000),
    /IGAPS_AUTHORITY_ENROLLMENT_BINDING/);
  await assert.rejects(verify({...records, rq: undefined}, trustPin, paths, clock), /IGAPS_RECORD_SIZE:rq/);
  console.log(JSON.stringify({schema: 'BKL046_IGAPS_V6_RECEIPT_PREFLIGHT_FIXTURE_V1',
    subjectSha256: SUBJECT, validTestReceiptsAccepted: true,
    refused: ['different-trust-root', 'different-arb-signature', 'wrong-kit', 'expired', 'missing-rq'],
    supervisorPrivateKeyReadByVerifier: false, enrollmentConsumed: false,
    admissionRequested: false, pixInsightStarted: false, scientificClosures: 0}, null, 2));
}

main().catch(error => { console.error(error.message); process.exitCode = 1; });
