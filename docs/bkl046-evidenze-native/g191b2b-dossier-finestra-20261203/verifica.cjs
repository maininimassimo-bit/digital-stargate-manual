'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const digest = value => crypto.createHash('sha256').update(value).digest('hex');
function load(file, pin) {
  const raw = fs.readFileSync(file);
  assert.equal(digest(raw), pin);
  const module = {exports: {}};
  vm.runInThisContext('(function(module,require){' + raw.toString('utf8') + '\n})', {filename: file})(
    module, require('node:module').createRequire(file));
  return module.exports;
}

function heldRecords(context, acquiredRaw, originalRaw, released) {
  assert.equal(digest(acquiredRaw), context.activeSha256);
  assert.equal(digest(originalRaw), context.originalSha256);
  const acquired = JSON.parse(acquiredRaw);
  const native = JSON.parse(originalRaw);
  assert(acquired.protocol === 'DSG_PI_SERIAL_V1' && acquired.milestone === 'BKL-046' &&
    acquired.operation === context.operation && acquired.reservation === context.reservation);
  assert.equal(native.pid, context.process.pid);
  assert.equal(/"creationFiletime":\s*(\d+)/.exec(originalRaw.toString('utf8'))[1], context.process.creationFiletime);
  const scope = {operation: context.operation, requestId: context.requestId, reservation: context.reservation,
    subjectSha256: context.subjectSha256, guardianPid: acquired.coordinatorPid,
    activeSha256: context.activeSha256};
  assert.equal(digest(Buffer.from(JSON.stringify(scope))), context.admissionBindingSha256);
  const {parentExitCode, releasedUTC, ...claim} = released;
  assert.deepEqual(claim, acquired);
  assert.equal(parentExitCode, 0);
  assert(Number.isFinite(Date.parse(releasedUTC)));
}

function main(root, ticketSource, exitSource, output) {
  const {verify} = load(ticketSource, 'fafee99353e54a1ec25d284e04bdc19944d5b819cdc0f439f70dd0ac8888b724');
  const {readSignedExit} = load(exitSource, '7a3be3179a27460fed3b0956a392b3339135315a6a7780ceaaefa380b4c27454');
  const read = name => fs.readFileSync(path.join(root, name));
  const contextRaw = read('context.json');
  const context = JSON.parse(contextRaw);
  const subject = read('review-subject.json');
  assert.equal(digest(subject), context.subjectSha256);
  assert.equal(context.subjectSha256, 'deac26f8f2921b62504630b7f3a3a76e5b0ab2b8fa8c50d5b0667ba35a3c219e');
  const acquiredRaw = read('r4-acquired.json'), originalRaw = read('r4-original.json');
  const released = JSON.parse(read('r4-released.json'));
  heldRecords(context, acquiredRaw, originalRaw, released);
  assert(read('preflight-trust.json').equals(read('trust.json')));
  const ticket = JSON.parse(read('ticket.json')).body;
  const expected = {requestId: context.requestId, reservation: context.reservation,
    subjectSha256: context.subjectSha256, admissionBindingSha256: context.admissionBindingSha256,
    root: ticket.launchContext.root, kit: ticket.launchContext.kit};
  const ticketOptions = {trustFile: path.join(root, 'trust.json'), trustSha256: digest(read('trust.json')),
    ticketFile: path.join(root, 'ticket.json'), expected, now: ticket.issuedMs, parentPid: context.process.pid};
  const startup = verify(ticketOptions);
  const binding = startup.context.config.binding;
  assert.equal(binding.nativePeer.creationFiletime, context.process.creationFiletime);
  assert.equal(binding.activeSha256, context.activeSha256);
  assert.equal(binding.originalSha256, context.originalSha256);
  assert.equal(binding.guardianPid, released.coordinatorPid);
  assert.equal(binding.operatorPid, JSON.parse(originalRaw).callerPid);
  assert.deepEqual(JSON.parse(read('ticket.claim')), {ticketSha256: startup.ticketSha256,
    requestId: context.requestId, processId: context.process.pid});
  const packet = JSON.parse(read('signed-packet.json'));
  const peer = read('peer-public.txt').toString('ascii').trim();
  const archive = read('numerical.zip');
  const signed = JSON.parse(readSignedExit(packet, peer, contextRaw, archive).bytes);
  const exit = JSON.parse(read('exit.json'));
  const identity = context.process;
  for (const [field, value] of Object.entries(identity)) assert.equal(exit[field], value);
  for (const [field, value] of Object.entries(signed.exit)) assert.equal(exit[field], value);
  assert.equal(exit.code, 0);
  assert.equal(exit.sameHandle, true);
  assert.equal(exit.normalClose, true);
  assert.equal(signed.captureSha256, digest(read('frame.bmp')));
  assert.equal(signed.consoleSha256, digest(read('console.txt')));
  assert.equal(signed.sealSha256, digest(read('numerical-seal.json')));
  assert.equal(signed.activeSha256, context.activeSha256);
  assert.equal(signed.originalSha256, context.originalSha256);
  assert(Date.parse(signed.observedUtc) <= Date.parse(released.releasedUTC));
  assert(read('console.txt').includes(Buffer.from([context.requestId, context.reservation, context.subjectSha256,
    context.admissionBindingSha256, context.inventorySha256].join(' '))));
  assert.throws(() => verify({...ticketOptions, parentPid: context.process.pid + 1}), /PROCESS_BINDING/);
  assert.throws(() => readSignedExit(packet, peer, contextRaw, Buffer.concat([archive, Buffer.of(0)])));
  assert.throws(() => heldRecords(context, acquiredRaw, originalRaw, {...released, parentExitCode: 37}));
  const names = fs.readdirSync(root).sort();
  const files = names.map(name => { const raw = read(name); return {name, bytes: raw.length, sha256: digest(raw)}; });
  fs.writeFileSync(output, JSON.stringify({
    schema: 'BKL046_G191B2B_REVIEW_REPLICA_READBACK_V1', files,
    witnessScope: true, trustMatchesPreflight: true, admissionBindingRecomputed: true,
    ticketAndClaimVerified: true, exitSignatureVerified: true, releaseMatchesAcquisition: true,
    refusals: ['wrongTicketPid', 'modifiedArchive', 'nonzeroReleaseRecord'],
    canonicalAdmission: false, productionTrustEstablished: false, nativeScientificAcceptance: false
  }, null, 2) + '\n', {flag: 'wx'});
}

main(...process.argv.slice(2));
