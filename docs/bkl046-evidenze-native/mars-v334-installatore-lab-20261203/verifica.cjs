'use strict';
const assert = require('node:assert/strict');
const cp = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const source = 'O:/BKL046-MARS-v11-riconciliazione-4cbfc473';
const powershell = 'C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe';
const pwsh = path.resolve(path.dirname(process.execPath), '../../native/powershell/pwsh.exe');
const files = [
  'avvia-riconciliazione.py', 'riconcilia.py', 'verifica-protetta.cjs', 'verifica-autorizzazione.cjs',
  'ispezione-registro.json', 'subject-candidato.json', 'emetti-autorizzazione.cjs',
];
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const publicKey = key => crypto.createPublicKey(key).export({format: 'der', type: 'spki'}).toString('base64');

function protect(mode, bytes) {
  assert(['Protect', 'Unprotect'].includes(mode));
  assert(Buffer.isBuffer(bytes) && bytes.length > 0 && bytes.length < 8192);
  const command = `
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Security
$inputStream=[Console]::OpenStandardInput()
$outputStream=[Console]::OpenStandardOutput()
$scratch=[IO.MemoryStream]::new()
$inputStream.CopyTo($scratch)
$inData=$scratch.ToArray()
$outData=$null
try {
    if ($inData.Length -lt 1 -or $inData.Length -ge 8192) { throw 'BLOB_SIZE' }
    $outData=[Security.Cryptography.ProtectedData]::${mode}(
        $inData, $null, [Security.Cryptography.DataProtectionScope]::CurrentUser)
    $outputStream.Write($outData,0,$outData.Length)
    $outputStream.Flush()
} finally {
    [Array]::Clear($inData,0,$inData.Length)
    if ($null -ne $outData) { [Array]::Clear($outData,0,$outData.Length) }
    $buf=$scratch.GetBuffer()
    [Array]::Clear($buf,0,$buf.Length)
    $scratch.Dispose()
}`;
  const result = cp.spawnSync(powershell, ['-NoProfile', '-NonInteractive', '-EncodedCommand',
    Buffer.from(command, 'utf16le').toString('base64')], {
    input: bytes, windowsHide: true, timeout: 12000, maxBuffer: 16384,
  });
  if (result.status !== 0 || !result.stdout?.length) throw new Error('DPAPI_LAB_' + mode.toUpperCase());
  return result.stdout;
}

function write(file, value) {
  fs.writeFileSync(file, value, {flag: 'wx', flush: true});
}

function lab(root, mode) {
  assert.equal(fs.realpathSync.native(root), path.normalize(root));
  assert.equal(path.dirname(root), fs.realpathSync.native(os.tmpdir()));
  assert(path.basename(root).startsWith('BKL046-v334-dpapi-lab-'));
  const {assemble, renew} = require(path.join(root, 'emetti-autorizzazione.cjs'));
  const {bytes, verify} = require(path.join(root, 'verifica-autorizzazione.cjs'));
  const blob = path.join(root, 'issuer.dpapi');
  const initialMetadata = path.join(root, 'initial.json');
  if (mode === 'initial') {
    const body = {schema: 'BKL046_RECOVERY_REVIEW_V1', decision: 'APPROVED',
      subjectSha256: hash(fs.readFileSync(path.join(root, 'subject-candidato.json')))};
    const roles = {};
    for (const role of ['ARB', 'RQ']) {
      const {privateKey} = crypto.generateKeyPairSync('ed25519');
      const review = {...body, role, ...(role === 'RQ' ? {arbSha256: roles.arb.reviewPin} : {})};
      const packet = bytes({body: review, signature: crypto.sign(null, bytes(review), privateKey).toString('base64')});
      write(path.join(root, 'verbali', role + '.json'), packet);
      const pub = publicKey(privateKey);
      roles[role.toLowerCase()] = {publicKey: pub, publicPin: hash(Buffer.from(pub)), reviewPin: hash(packet)};
    }
    const {privateKey} = crypto.generateKeyPairSync('ed25519');
    const der = privateKey.export({format: 'der', type: 'pkcs8'});
    try { write(blob, protect('Protect', der)); }
    finally { der.fill(0); }
    const issued = assemble({...roles, issuerPrivate: privateKey, ttlMs: 60000});
    write(initialMetadata, bytes({...issued, nodeProcessId: process.pid}));
    return;
  }
  assert.equal(mode, 'renewal');
  const issued = JSON.parse(fs.readFileSync(initialMetadata));
  assert.notEqual(process.pid, issued.nodeProcessId);
  const ciphertext = fs.readFileSync(blob);
  const mutated = Buffer.from(ciphertext);
  mutated[Math.floor(mutated.length / 2)] ^= 1;
  assert.throws(() => protect('Unprotect', mutated), /DPAPI_LAB_UNPROTECT/);
  const der = protect('Unprotect', ciphertext);
  let issuerPrivate;
  try { issuerPrivate = crypto.createPrivateKey({key: der, type: 'pkcs8', format: 'der'}); }
  finally { der.fill(0); }
  assert.equal(publicKey(issuerPrivate), issued.issuer);
  const renewalArgs = {source: issued.source, trustSha256: issued.trustSha256,
    originalIssuanceSha256: issued.authorizationSha256, ttlMs: 60000};
  assert.throws(() => renew({...renewalArgs, issuerPrivate: crypto.generateKeyPairSync('ed25519').privateKey}),
    /RECOVERY_ISSUER_RENEWAL_KEY/);
  const renewed = renew({...renewalArgs, issuerPrivate});
  const read = leaf => fs.readFileSync(path.join(issued.source, leaf));
  assert.equal(hash(read('issuance.json')), issued.authorizationSha256);
  const authRaw = fs.readFileSync(renewed.file);
  assert.equal(hash(authRaw), renewed.authorizationSha256);
  const verified = verify({trustRaw: read('trust.json'), trustSha256: issued.trustSha256,
    subjectRaw: read('subject.json'), scriptRaw: read('riconcilia.py'), inspectionRaw: read('ispezione-registro.json'),
    arbRaw: read('arb.json'), rqRaw: read('rq.json'), issuanceRaw: authRaw});
  assert.equal(verified.subjectSha256, issued.subjectSha256);
}

function inspectInstaller(root) {
  const installer = path.join(source, 'installa-custodia.ps1');
  assert.equal(hash(fs.readFileSync(installer)),
    'dad2f16ee7d36d7eddf400c357df1214408065ffde1e10efaf4356672ef79b92');
  const issue = JSON.parse(fs.readFileSync(path.join(root, 'initial.json')));
  const historical = JSON.parse(fs.readFileSync(path.join(source, 'emissione-reale.json')));
  const archive = JSON.parse(fs.readFileSync(path.join(issue.source, 'publication.json')));
  const stage = path.resolve(source, 'attivazione-' + crypto.randomBytes(16).toString('hex'));
  const protectedDirectory = 'C:/Program Files/DSG-MARS-Recovery-4cbfc473';
  assert.equal(fs.existsSync(protectedDirectory), false);
  const inspect = ({source: folder, manifestSha256, trustSha256}) =>
    cp.spawnSync(pwsh, ['-NoProfile', '-NonInteractive', '-File', installer, '-Source', folder,
      '-ManifestSha256', manifestSha256, '-ExpectedTrustSha256', trustSha256, '-Mode', 'Inspect'],
      {windowsHide: true, encoding: 'utf8', timeout: 30000});
  fs.mkdirSync(stage);
  try {
    for (const leaf of [...Object.keys(archive.files), 'publication.json']) {
      assert.equal(path.basename(leaf), leaf);
      fs.copyFileSync(path.join(issue.source, leaf), path.join(stage, leaf), fs.constants.COPYFILE_EXCL);
    }
    const active = {source: stage, manifestSha256: issue.manifestSha256, trustSha256: issue.trustSha256};
    const valid = inspect(active);
    assert.equal(valid.status, 0, 'Fixture inspection failed: ' + valid.stderr);
    const observed = JSON.parse(valid.stdout);
    assert(observed.files === 11 && observed.installed === false && observed.targetExists === false &&
      observed.trustSha256 === issue.trustSha256 && observed.subjectSha256 === issue.subjectSha256);
    const wrongTrust = inspect({...active, trustSha256: historical.trustSha256});
    assert.notEqual(wrongTrust.status, 0);
    assert.match(wrongTrust.stderr, /RECOVERY_INSTALL_PUBLICATION_SCOPE/);
    const expired = inspect(historical);
    assert.notEqual(expired.status, 0);
    assert.match(expired.stderr, /RECOVERY_TIME/);
    fs.appendFileSync(path.join(stage, 'issuance.json'), Buffer.from(' '));
    const altered = inspect(active);
    assert.notEqual(altered.status, 0);
    assert.match(altered.stderr, /RECOVERY_INSTALL_PIN issuance.json/);
    assert.equal(fs.existsSync(protectedDirectory), false);
  } finally {
    assert.equal(fs.realpathSync.native(stage).toLowerCase(), stage.toLowerCase());
    assert.equal(path.dirname(stage).toLowerCase(), path.normalize(source).toLowerCase());
    assert(/^attivazione-[a-f0-9]{32}$/.test(path.basename(stage)));
    const leaves = fs.readdirSync(stage, {withFileTypes: true});
    assert(leaves.every(entry => entry.isFile() && !entry.isSymbolicLink()));
    for (const leaf of leaves) fs.unlinkSync(path.join(stage, leaf.name));
    fs.rmdirSync(stage);
  }
}

function main(output) {
  const temp = fs.realpathSync.native(os.tmpdir());
  const root = fs.mkdtempSync(path.join(temp, 'BKL046-v334-dpapi-lab-'));
  try {
    for (const name of files) fs.copyFileSync(path.join(source, name), path.join(root, name), fs.constants.COPYFILE_EXCL);
    const required = 'bbfc4a2e3c64e07c2d897830a207a08bba45e5763789dbd159d36531fdda8b38';
    assert.equal(hash(fs.readFileSync(path.join(root, 'verifica-autorizzazione.cjs'))), required);
    assert.equal(hash(fs.readFileSync(path.join(root, 'emetti-autorizzazione.cjs'))),
      'c671727672aadc43430de7b7f07fe097ce82a040ae5af1c2f3e4256d5acdde68');
    fs.mkdirSync(path.join(root, 'verbali'));
    for (const mode of ['initial', 'renewal']) {
      const run = cp.spawnSync(process.execPath, [__filename, mode, root], {
        stdio: ['ignore', 'ignore', 'ignore'], windowsHide: true, timeout: 45000,
      });
      assert.equal(run.status, 0, 'Fixture child failed: ' + mode);
    }
    inspectInstaller(root);
    write(output, JSON.stringify({
      schema: 'BKL046_MARS_V334_DPAPI_LAB_INSTALLER_INSPECTION_V1',
      sameIssuerInSeparateProcess: true, currentUserDpapi: true, modifiedBlobRejected: true,
      wrongRenewalKeyRejected: true, renewedSignatureAccepted: true, originalIssuanceUnchanged: true,
      exactInstallerAcceptedNewInitialCapsuleInInspectMode: true, verifiedInstallerFiles: 11,
      installerRefusedDifferentTrust: true, installerRefusedExpiredProductionCapsule: true,
      installerRefusedAlteredIssuance: true, protectedTargetCreated: false,
      syntheticReviewKeys: true, productionIssuance: false, canonicalMutation: false
    }, null, 2) + '\n');
  } finally {
    for (const entry of fs.readdirSync(root, {withFileTypes: true})) {
      assert(!entry.isSymbolicLink());
    }
    assert.equal(path.dirname(fs.realpathSync.native(root)), temp);
    fs.rmSync(root, {recursive: true, force: false});
  }
}

const [mode, root] = process.argv.slice(2);
if (mode === 'initial' || mode === 'renewal') lab(root, mode);
else main(mode);
