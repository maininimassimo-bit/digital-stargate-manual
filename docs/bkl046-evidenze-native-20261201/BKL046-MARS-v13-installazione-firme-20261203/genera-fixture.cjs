'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {bytes, hash, subjects, operation} = require('./verifica-revisioni.cjs');
const {verify, names, pub} = require('./verifica-pubblicazione.cjs');
const stage = process.argv[2];
const summaryRaw = fs.readFileSync(path.join(stage,'piani','consegna-revisione.json'));
const summary = JSON.parse(summaryRaw);
const now = Date.now();
const sign = (body,key) => bytes({body, signature:crypto.sign(null,bytes(body),key).toString('base64')});
const keys = Object.fromEntries(['arb','rq','deployment','operator'].map(role =>
  [role,crypto.generateKeyPairSync('ed25519').privateKey]));

function request(sequence, files, trustPin = hash(files['trust.json']), clock = now) {
  const pins = Object.fromEntries(names.map(name => [name,hash(files[name])]));
  const publication = bytes({schema:'BKL046_MARS_PROTECTED_ACTIVATION_V1', sequence, files:pins});
  return {files, publication, publicationPin:hash(publication), summaryRaw, trustedTrustPin:trustPin, now:clock};
}

function fixture(sequence) {
  const plan = summary.runs.find(run => run.sequence === sequence);
  const dir = path.join(stage,'piani','avvio-'+sequence);
  const subject = JSON.parse(fs.readFileSync(path.join(dir,'subject.json')));
  const trust = bytes({schema:'MARS_FORMAT_ROLE_TRUST_V1', ...Object.fromEntries(
    Object.entries(keys).map(([role,privateKey]) => [role,pub(privateKey)]))});
  const common = {schema:'MARS_FORMAT_REVIEW_V1', operation, decision:'APPROVED', subjectSha256:subjects[sequence]};
  const arb = sign({...common, role:'ARB'},keys.arb);
  const rq = sign({...common, role:'RQ', arbSha256:hash(arb)},keys.rq);
  const sessionNonce = crypto.randomBytes(16).toString('hex');
  const times = {notBeforeMs:now, expiresAtMs:now+60000, sessionNonce};
  const deployed = sign({schema:'MARS_FORMAT_NATIVE_ENROLLMENT_V1', operation, host:'DSG-SHARED',
    subjectSha256:subjects[sequence], arbSha256:hash(arb), rqSha256:hash(rq), launcherSha256:plan.manifestSha256,
    pixInsightSha256:subject.pixInsightSha256, r4ManifestSha256:subject.r4ManifestSha256, ...times,
    operatorPublic:pub(keys.operator)},keys.deployment);
  const operator = sign({schema:'MARS_FORMAT_OPERATOR_GRANT_V1', operation, enrollmentSha256:hash(deployed), ...times,
    maxStarts:1, actions:['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE']},keys.operator);
  const anchor = bytes({schema:'MARS_FORMAT_UI_QUALIFICATION_ANCHOR_V1', manifestSha256:plan.manifestSha256,
    trustSha256:hash(trust), subjectSha256:subjects[sequence], python:summary.python, pythonSha256:summary.pythonSha256,
    claimsRoot:summary.claimsRoot, claimsIdentity:summary.claimsIdentity, outputRoot:summary.outputRoot, sessionNonce});
  return {'trust.json':trust, 'arb.json':arb, 'rq.json':rq, 'operator.json':operator,
    'deployment.json':deployed, 'production-anchor.json':anchor, 'subject.json':bytes(subject),
    'launcher-manifest.json':fs.readFileSync(path.join(dir,'launcher-manifest.json')),
    'python-deployment.json':fs.readFileSync(path.join(dir,'python-deployment.json')),
    'runtime-manifest.json':fs.readFileSync(path.join(stage,'rilettura-2','manifest-runtime.json'))};
}

function rejects(input, error) {
  assert.throws(() => verify(input), exc => exc.message.includes(error));
  return error;
}

const os = require('node:os');
for (const sequence of [1,2]) {
  const valid = fixture(sequence);
  const badGrant = sign(JSON.parse(valid['operator.json']).body, keys.arb);
  for (const [label, files] of [['valid',valid],['wrongSigner',{...valid,'operator.json':badGrant}]]) {
    const folder = path.join(os.tmpdir(),'dsg-mars-v13-control-fixture-'+crypto.randomUUID().replaceAll('-',''));
    fs.mkdirSync(folder);
    const input = request(sequence, files);
    for (const [name,raw] of Object.entries({...files,'publication.json':input.publication})) {
      fs.writeFileSync(path.join(folder,name),raw,{flag:'wx'});
    }
    console.log(JSON.stringify({sequence,label,folder,publicationPin:input.publicationPin,trustPin:input.trustedTrustPin}));
  }
}