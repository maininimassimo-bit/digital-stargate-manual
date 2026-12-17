'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {waitForTicket} = require('./startup_ticket.cjs');
const {stageTicket} = require('./launcher.cjs');
const {verify} = require('./ticket.cjs');

const [out, bundle] = process.argv.slice(2);
const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');
const requestId = '10000000-1000-4000-9000-000000000001';
const reservation = '20000000-2000-4000-9000-000000000001';
const operation = 'BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001';
const subjectSha256 = 'a'.repeat(64);
const admissionBindingSha256 = 'b'.repeat(64);
const key = crypto.generateKeyPairSync('ed25519');

async function main() {
  const waiting = path.join(out, 'waiting');
  const incomplete = path.join(out, 'incomplete');
  const invalid = path.join(out, 'invalid');
  for (const folder of [waiting, incomplete, invalid]) fs.mkdirSync(folder);
  const staleTicket = path.join(incomplete, 'ticket.json');
  fs.writeFileSync(staleTicket, '{');
  await assert.rejects(waitForTicket(staleTicket, {waitMs: 120, intervalMs: 10}),
    /IGAPS_STARTUP_TICKET_TIMEOUT/);
  fs.writeFileSync(path.join(invalid, 'ticket.ready'), 'foreign marker');
  await assert.rejects(waitForTicket(path.join(invalid, 'ticket.json')),
    /IGAPS_STARTUP_TICKET_SIGNAL/);

  const trustFile = path.join(out, 'trust.json');
  const trust = Buffer.from(JSON.stringify({schema: 'BKL046_IGAPS_BOOTSTRAP_ROLE_TRUST_V1', subjectSha256,
    supervisorPublic: key.publicKey.export({type: 'spki', format: 'der'}).toString('base64')}));
  fs.writeFileSync(trustFile, trust, {flag: 'wx'});
  const expected = {requestId, reservation, subjectSha256, admissionBindingSha256,
    root: path.join(out, 'numerical'), kit: path.join(out, 'kit')};
  const pid = 2245;
  const binding = {...expected, operation, nativePeer: {pid, creationFiletime: '134400000010000001'}};
  const now = Date.now();
  const body = {schema: 'BKL046_IGAPS_BOOTSTRAP_TICKET_V1', operation, ticketId: crypto.randomUUID(),
    issuedMs: now, expiresMs: now + 1000,
    launchContext: {root: expected.root, kit: expected.kit, config: {binding}}};
  const signature = crypto.sign(null, Buffer.from(JSON.stringify(body)), key.privateKey).toString('base64');
  const bytes = Buffer.from(JSON.stringify({body, signature}));
  const ticket = path.join(waiting, 'ticket.json');

  let released = false;
  const wait = waitForTicket(ticket, {waitMs: 1000, intervalMs: 10}).then(() => { released = true; });
  assert.equal(released, false);
  assert.deepEqual(stageTicket(waiting, bytes, sha(bytes)), {sha256: sha(bytes)});
  await wait;
  assert.equal(released, true);
  assert.throws(() => stageTicket(waiting, bytes, sha(bytes)), {code: 'EEXIST'});
  const policy = {trustFile, trustSha256: sha(trust), ticketFile: ticket, expected, now, parentPid: pid};
  assert.deepEqual(verify(policy).context, body.launchContext);
  assert.throws(() => verify({...policy, parentPid: pid + 1}), /IGAPS_BOOTSTRAP_PROCESS_BINDING/);
  assert.throws(() => verify({...policy, now: body.expiresMs}), /IGAPS_BOOTSTRAP_EXPIRED_OR_FUTURE/);
  const {render} = require('./source_factory.cjs');
  const moduleNames = ['storage_external_process.js','adattatore.js','controllo-bilineare.js',
    'corpo.js','bootstrap.js','native_terminal.js','bootstrap_entry.cjs','ticket.cjs',
    'endpoint.cjs','storage_wire.cjs','lease_channel.cjs','storage.cjs','startup_ticket.cjs'];
  const variants = new Set(['storage_external_process.js','startup_ticket.cjs']);
  const modules = Object.fromEntries(moduleNames.map(name =>
    [name, fs.readFileSync(path.join(variants.has(name) ? __dirname : bundle, name))]));
  const subjectBytes = Buffer.from(JSON.stringify({scope:'BKL046_IGAPS_COMPLETE_VM_LAUNCHER',
    operation, memberSha256: Object.fromEntries(Object.entries(modules).map(([name, raw]) => [name, sha(raw)]))}));
  const pin = sha(subjectBytes);
  const dispatchRoot = path.join(out, 'dispatch');
  const entry = render({subjectBytes, subjectSha256: pin, modules,
    binding: {...binding, subjectSha256: pin},
    layout: {root: expected.root, kit: expected.kit, dispatchRoot,
      runDir: path.join(dispatchRoot, requestId), moduleDir: bundle,
      trustFile, trustSha256: sha(trust), nodeExecutable: fs.realpathSync.native(process.execPath),
      nodeSha256: sha(fs.readFileSync(process.execPath))}});
  const descriptor = JSON.parse(entry.descriptorBytes);
  assert.equal(descriptor.bridgePins['startup_ticket.cjs'], sha(modules['startup_ticket.cjs']));
  assert(entry.entryBytes.toString().includes("load('startup_ticket.cjs').waitForTicket("));
  assert(entry.scriptBytes.toString().includes('openIgapsStorageStream(bridge,binding,24000)'));
  const bridge = path.join(out, 'generated.cjs');
  fs.writeFileSync(bridge, entry.entryBytes, {flag: 'wx'});
  assert.equal(require('node:child_process').spawnSync(process.execPath, ['--check', bridge]).status, 0);
  console.log(JSON.stringify({startupBridgeGenerated: true, partialTicketTimedOut: true, badMarkerRejected: true,
    signedTicketReleased: true, restagingRejected: true, otherPidRejected: true,
    expiredTicketRejected: true, pixInsightStarted: false}, null, 2));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
