'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { manifest } = require('../BKL046-051-R4-Pubblicazione-Ripresa-20261209/catalogo.cjs');
const { buildIntent, intentSha256, verify } = require('./mandato.cjs');

const workspace = path.dirname(__dirname);
const fixture = path.join(workspace, 'BKL046-051-R4-Pubblicazione-Ripresa-20261209', 'replica-pubblicazione-8BGZR9');
const catalogue = manifest({ authorityDirectory: path.join(fixture, 'firma-effimera'),
    commonTrustSha256: '02c18d8c7b90c0fe2277854a0fc9d447bcf9a46460e440f8d146e63fea38c77f',
    f06SubjectFile: path.join(workspace, 'BKL051-F06-PREPARE-Durata-Intera-20261209', 'replica-offline', 'review-subject.json'),
    f06SubjectSha256: 'a46dd17d497d840d9430ffe62b95857f735befbdff7c40c8d3c134a328d656a5',
    commonSubjectSha256: '9c9542b41ab7c074ad475965906005eb54925d40e0f27c94bdcf82db66b06fbb' });
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const installerSha256 = sha(fs.readFileSync(path.join(workspace, 'BKL046-051-R4-Ripresa-Custodia-Windows-20261209', 'ripresa.cjs')));
const owner = crypto.generateKeyPairSync('ed25519');
const foreign = crypto.generateKeyPairSync('ed25519');
const ownerDer = owner.publicKey.export({ type: 'spki', format: 'der' });
const intent = buildIntent(catalogue, installerSha256);
const grant = { action: 'PUBLISH_WHILE_PROTECTED', expiresAtMs: 2000, intentSha256: intentSha256(intent),
    notBeforeMs: 1000, protocol: 'DSG_R4_PROTECTED_PUBLICATION_MANDATE_V1' };
const sign = (body, identity = owner) => Buffer.from(JSON.stringify({ body,
    signature: crypto.sign(null, Buffer.from(JSON.stringify(body)), identity.privateKey).toString('base64') }));
let clock = 1500;
const args = { mandateRaw: sign(grant), trustedOwnerSpki: ownerDer.toString('base64'),
    trustedOwnerSha256: sha(ownerDer), installerSha256, catalogue, now: () => clock };
const live = { host: intent.host, root: intent.root, stateChain: intent.stateChain,
    lock: intent.lock, archive: intent.archive, lockHeld: true, lockReadonly: true, activeRecord: false };
const authorize = verify(args);
for (const [prefix, step] of catalogue.steps.entries()) assert(authorize({ live, step, prefix }));

const step = catalogue.steps[0];
const rejected = [];
function reject(name, run, error) {
    assert.throws(run, error);
    rejected.push(name);
}
reject('wrongAuthority', () => verify({ ...args, mandateRaw: sign(grant, foreign) }), /F06_AUTHORITY_SIGNATURE/);
reject('wrongOwnerPin', () => verify({ ...args, trustedOwnerSha256: '0'.repeat(64) }), /R4_MANDATE_OWNER_PIN/);
reject('reopenScope', () => verify({ ...args, mandateRaw: sign({ ...grant, action: 'REOPEN' }) }), /R4_MANDATE_ACTION/);
reject('wrongInstaller', () => verify({ ...args, installerSha256: '0'.repeat(64) }), /R4_MANDATE_SCOPE/);
const reversed = [catalogue.steps[1], catalogue.steps[0], ...catalogue.steps.slice(2)];
reject('reorderedPhases', () => verify({ ...args, catalogue: { ...catalogue, steps: reversed } }), /R4_MANDATE_SCOPE/);
reject('alteredCandidate', () => verify({ ...args, catalogue: { ...catalogue,
    bytes: new Map(catalogue.bytes).set(step.id, Buffer.from('altered')) } }), /R4_MANDATE_STEP_PIN/);
for (const [field, value, code] of [
    ['host', 'WRONG-VM', 'HOST'], ['root', 'K:\\another', 'ROOT'], ['stateChain', [], 'CHAIN'],
    ['lock', [], 'LOCK'], ['archive', [], 'ARCHIVE'], ['activeRecord', true, 'PROTECTION'],
    ['lockHeld', false, 'PROTECTION'], ['lockReadonly', false, 'PROTECTION'],
]) reject(field, () => authorize({ live: { ...live, [field]: value }, step, prefix: 0 }), new RegExp(`R4_MANDATE_LIVE_${code}`));
reject('wrongPhase', () => authorize({ live, step, prefix: 1 }), /R4_MANDATE_PHASE/);
clock = 2000;
reject('expiredDuringExecution', () => authorize({ live, step, prefix: 0 }), /R4_MANDATE_WINDOW/);
clock = 999;
reject('notYetValid', () => verify(args), /R4_MANDATE_WINDOW/);

console.log(JSON.stringify({ fixtureOnly: true, boundPhases: catalogue.steps.length, rejected,
    realMandateIssued: false, canonicalWritten: false, admissionRequested: false }));
