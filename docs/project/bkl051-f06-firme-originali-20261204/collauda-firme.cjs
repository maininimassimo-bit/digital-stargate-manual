'use strict';

const {generateKeyPairSync, sign} = require('node:crypto');
const fs = require('node:fs');
const {canonical,hash,statement,verify} = require('./verifica-firme.cjs');

const [reportFile,trustFile,signatureFile,checksFile] = process.argv.slice(2);
const report = JSON.parse(fs.readFileSync(reportFile));
const context = hash('BKL051 laboratory fixture, no operational authority');
const protocol = 'DSG_BKL051_F06_CAPTURE_EVIDENCE_V1';
const keys = Object.fromEntries(['camera','acquisition','clock'].map(role => [role,generateKeyPairSync('ed25519')]));
const trust = {protocol,context,publicKeys:Object.fromEntries(Object.entries(keys).map(([role, pair]) =>
    [role,pair.publicKey.export({format:'der',type:'spki'}).toString('base64')]))};
const trustRaw = Buffer.from(canonical(trust));
const expectedTrustSha256 = hash(trustRaw);
const roleFor = name => name.startsWith('camera-') ? 'camera' : name.includes('-clock.') ? 'clock' : 'acquisition';
const seal = (snapshot, overrides = {}) => ({signatures:Object.fromEntries(snapshot.sourceFiles.map(item => {
    const role = roleFor(item.file);
    return [item.file,sign(null,statement(snapshot,context,expectedTrustSha256,item,role),
        keys[overrides[item.file] || role].privateKey).toString('base64')];
}))});
const sealAll = seal(report);
const signaturesRaw = Buffer.from(canonical(sealAll));
const config = {report,context,trustRaw,expectedTrustSha256,signaturesRaw};
const good = verify(config);
if (good.verifiedSourceSignatures !== 5 || good.verifiedSlots !== 240 || good.physicalOriginProvenByVerifier) {
    throw Error('Positive fixture failed');
}

function reject(patch, expected) {
    try { verify({...config,...patch}); }
    catch (error) { if (error.message === expected) return expected; throw error; }
    throw Error('Accepted '+expected);
}

const differentTelemetry = {...report,telemetrySha256:hash('another capture telemetry')};
const differentPlan = {...report,planSha256:hash('another approved capture configuration')};
const alteredSource = structuredClone(report);
alteredSource.sourceFiles[0].sha256 = hash('swapped original');
const swapped = structuredClone(sealAll);
[swapped.signatures['session-1-clock.original'],swapped.signatures['session-2-clock.original']] =
    [swapped.signatures['session-2-clock.original'],swapped.signatures['session-1-clock.original']];
const incomplete = structuredClone(sealAll);
delete incomplete.signatures['session-2-clock.original'];
const duplicateKey = Buffer.from(signaturesRaw.toString().replace('"signatures":{','"signatures":{},"signatures":{'));
const malformed = structuredClone(sealAll);
malformed.signatures['camera-attestation.original'] = 'bad';
const wrongRole = seal(report,{'session-1-clock.original':'acquisition'});
const failures = [
    reject({expectedTrustSha256:hash('substituted trust')},'EVIDENCE_TRUST_PIN'),
    reject({context:hash('different capture context')},'EVIDENCE_TRUST_SCOPE'),
    reject({report:differentTelemetry},'EVIDENCE_SIGNATURE_INVALID'),
    reject({report:differentPlan},'EVIDENCE_SIGNATURE_INVALID'),
    reject({report:alteredSource},'EVIDENCE_SIGNATURE_INVALID'),
    reject({signaturesRaw:Buffer.from(canonical(swapped))},'EVIDENCE_SIGNATURE_INVALID'),
    reject({signaturesRaw:Buffer.from(canonical(wrongRole))},'EVIDENCE_SIGNATURE_INVALID'),
    reject({signaturesRaw:Buffer.from(canonical(incomplete))},'EVIDENCE_SIGNATURE_ROSTER'),
    reject({signaturesRaw:duplicateKey},'EVIDENCE_SIGNATURE_ENCODING'),
    reject({signaturesRaw:Buffer.from(canonical(malformed))},'EVIDENCE_SIGNATURE_FORMAT'),
];
for (const [file, raw] of [[trustFile,trustRaw],[signatureFile,signaturesRaw],
    [checksFile,Buffer.from(JSON.stringify({context,expectedTrustSha256,failures}))]]) {
    fs.writeFileSync(file,raw,{flag:'wx'});
}
