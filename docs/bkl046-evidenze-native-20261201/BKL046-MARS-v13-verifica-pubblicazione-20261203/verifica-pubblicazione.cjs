'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { bytes, hash, subjects, operation, verifyReview } = require('./verifica-revisioni.cjs');

const summaryPin = 'f09c8e51a3d89a6515f3b1773f1e6634e9fc28c93e10c62bb35545b4972fc030';
const names = ['arb.json', 'deployment.json', 'launcher-manifest.json', 'operator.json',
  'production-anchor.json', 'python-deployment.json', 'rq.json', 'runtime-manifest.json', 'subject.json', 'trust.json'];
const hex = /^[a-f0-9]{64}$/;
const pub = key => crypto.createPublicKey(key).export({format:'der', type:'spki'}).toString('base64');

function decode(raw) {
  assert(Buffer.isBuffer(raw) && raw.length > 0 && raw.length < 8 * 1024 * 1024, 'PACKAGE_SIZE');
  const obj = JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(raw));
  assert(bytes(obj).equals(raw), 'PACKAGE_CANONICAL');
  return obj;
}

function read(file) {
  const stat = fs.lstatSync(file);
  assert(stat.isFile() && stat.nlink === 1 && stat.size > 0 && stat.size < 8 * 1024 * 1024, 'PACKAGE_FILE');
  return fs.readFileSync(file);
}

function checkPin(raw, pin, code) {
  assert(typeof pin === 'string' && hex.test(pin) && hash(raw) === pin, code);
}

function key(encoded) {
  assert(typeof encoded === 'string' && encoded.length < 200, 'PACKAGE_KEY');
  const parsed = crypto.createPublicKey({key:Buffer.from(encoded,'base64'), format:'der', type:'spki'});
  assert(parsed.asymmetricKeyType === 'ed25519' &&
    parsed.export({format:'der',type:'spki'}).toString('base64') === encoded, 'PACKAGE_KEY');
  return parsed;
}

function checkSigned(raw, publicKey, body, code) {
  const envelope = decode(raw);
  assert.deepEqual(Object.keys(envelope).sort(), ['body','signature'], code);
  assert(bytes(envelope.body).equals(bytes(body)), code);
  assert(typeof envelope.signature === 'string', code);
  const sig = Buffer.from(envelope.signature, 'base64');
  assert(sig.length === 64 && sig.toString('base64') === envelope.signature &&
    crypto.verify(null, bytes(body), key(publicKey), sig), code);
}

function verify({ files, publication, publicationPin, summaryRaw, trustedTrustPin, now }) {
  checkPin(publication, publicationPin, 'PACKAGE_INDEX_PIN');
  checkPin(summaryRaw, summaryPin, 'PACKAGE_SUMMARY_PIN');
  const summary = JSON.parse(summaryRaw);
  const index = decode(publication);
  assert(index.schema === 'BKL046_MARS_PROTECTED_ACTIVATION_V1' && [1,2].includes(index.sequence), 'PACKAGE_INDEX');
  assert.deepEqual(Object.keys(index.files).sort(), names, 'PACKAGE_INDEX_FILES');
  assert.deepEqual(Object.keys(files).sort(), names, 'PACKAGE_FILES');
  for (const name of names) checkPin(files[name], index.files[name], 'PACKAGE_FILE_PIN ' + name);
  checkPin(files['trust.json'], trustedTrustPin, 'PACKAGE_TRUST_PIN');
  const trust = decode(files['trust.json']);
  assert(trust.schema === 'MARS_FORMAT_ROLE_TRUST_V1', 'PACKAGE_TRUST_SCHEMA');
  assert.deepEqual(Object.keys(trust).sort(), ['arb','deployment','operator','rq','schema'], 'PACKAGE_TRUST_SCOPE');
  assert.equal(new Set([trust.arb,trust.rq,trust.deployment,trust.operator]).size, 4, 'PACKAGE_DISTINCT_KEYS');

  const seq = index.sequence;
  const plan = summary.runs.find(run => run.sequence === seq);
  checkPin(files['launcher-manifest.json'], plan.manifestSha256, 'PACKAGE_MANIFEST_PIN');
  checkPin(files['python-deployment.json'], plan.configurationSha256, 'PACKAGE_CONFIGURATION_PIN');
  checkPin(files['runtime-manifest.json'], summary.runtimeManifestSha256, 'PACKAGE_RUNTIME_PIN');
  const subject = decode(files['subject.json']);
  const reviews = verifyReview({sequence:seq, subjectRaw:files['subject.json'], arbRaw:files['arb.json'],
    rqRaw:files['rq.json'], arbPublic:trust.arb, rqPublic:trust.rq});
  const enrollment = decode(files['deployment.json']).body;
  const {notBeforeMs, expiresAtMs, sessionNonce} = enrollment;
  assert(Number.isSafeInteger(now) && Number.isSafeInteger(notBeforeMs) && Number.isSafeInteger(expiresAtMs) &&
    notBeforeMs <= now && now < expiresAtMs && expiresAtMs - notBeforeMs >= 60000 &&
    expiresAtMs - notBeforeMs <= 3600000 && /^[a-f0-9]{32}$/.test(sessionNonce), 'PACKAGE_ENROLLMENT_TIME_OR_NONCE');

  const deployed = {schema:'MARS_FORMAT_NATIVE_ENROLLMENT_V1', operation, host:'DSG-SHARED',
    subjectSha256:subjects[seq], arbSha256:reviews.arbSha256, rqSha256:reviews.rqSha256,
    launcherSha256:plan.manifestSha256, pixInsightSha256:subject.pixInsightSha256, r4ManifestSha256:subject.r4ManifestSha256,
    notBeforeMs, expiresAtMs, sessionNonce, operatorPublic:trust.operator};
  checkSigned(files['deployment.json'], trust.deployment, deployed, 'PACKAGE_DEPLOYMENT_SIGNATURE');
  const operator = {schema:'MARS_FORMAT_OPERATOR_GRANT_V1', enrollmentSha256:hash(files['deployment.json']),
    operation, sessionNonce, notBeforeMs, expiresAtMs, maxStarts:1,
    actions:['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE']};
  checkSigned(files['operator.json'], trust.operator, operator, 'PACKAGE_OPERATOR_SIGNATURE');
  const anchor = {schema:'MARS_FORMAT_UI_QUALIFICATION_ANCHOR_V1', manifestSha256:plan.manifestSha256,
    trustSha256:trustedTrustPin, subjectSha256:subjects[seq], python:summary.python, pythonSha256:summary.pythonSha256,
    claimsRoot:summary.claimsRoot, claimsIdentity:summary.claimsIdentity, outputRoot:summary.outputRoot, sessionNonce};
  assert(bytes(anchor).equals(files['production-anchor.json']), 'PACKAGE_ANCHOR_SCOPE');

  return {sequence:seq, publicationSha256:publicationPin, trustSha256:trustedTrustPin,
    filesVerified:names.length, signaturesVerified:4, expiresAtMs,
    installationPerformed:false, admissionRequested:false};
}

if (require.main === module) {
  const [folder, publicationPin, trustedTrustPin, summary] = process.argv.slice(2);
  assert(folder && summary && process.argv.length === 6, 'PACKAGE_ARGUMENTS');
  const files = Object.fromEntries(names.map(name => [name, read(path.join(folder, name))]));
  console.log(JSON.stringify(verify({files, publication:read(path.join(folder,'publication.json')),
    publicationPin, trustedTrustPin, summaryRaw:read(summary), now:Date.now()})));
}

module.exports = {verify, names, pub};