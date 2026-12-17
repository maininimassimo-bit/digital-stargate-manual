'use strict';
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {execFileSync} = require('node:child_process');

const [launcher, python, sessionText] = process.argv.slice(2);
const session = Number(sessionText);
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const digest = file => hash(fs.readFileSync(file));
const nodePin = 'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484';
const pythonPin = 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
if (process.env.COMPUTERNAME?.toUpperCase() !== 'DSG-SHARED' || digest(process.execPath) !== nodePin ||
    digest(python) !== pythonPin || !Number.isSafeInteger(session) || session <= 0) {
    throw Error('Readiness runtime differs');
}
const manifestPath = path.join(launcher, 'launcher-manifest.json');
const manifestHash = 'cc6db923860b1c5e2b4d8cde19b29f25b0092ecfbaa51fa18618d271df91542e';
if (digest(manifestPath) !== manifestHash) throw Error('Wrong launcher manifest');
const manifest = JSON.parse(fs.readFileSync(manifestPath));
if (Object.keys(manifest).length !== 24) throw Error('Wrong manifest size');
for (const [member, pin] of Object.entries(manifest)) {
    if (!/^[a-z0-9-]+\.(?:cjs|ps1|py)$/.test(member) || digest(path.join(launcher, member)) !== pin) {
        throw Error('Launcher member differs: ' + member);
    }
}
const {verifyInstalled} = require(path.join(launcher, 'coordinator-binding.cjs'));
const {preflight} = require(path.join(launcher, 'preflight-runtime.cjs'));
const {readTrust} = require(path.join(launcher, 'authority.cjs'));
const coordination = 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const activePath = path.join(coordination, 'state', 'active.json');
const activeRaw = fs.readFileSync(activePath);
const active = JSON.parse(activeRaw);
const r4 = verifyInstalled({fs, crypto});
const py = [
    'import hashlib,json,os,pathlib,sys,types',
    'p=pathlib.Path(sys.argv[1]); raw=p.read_bytes()',
    'if hashlib.sha256(raw).hexdigest()!=sys.argv[2]:raise ValueError("R4 changed")',
    'm=types.ModuleType("f06_readonly_inventory");m.__file__=str(p);sys.modules[m.__name__]=m',
    'exec(compile(raw,str(p),"exec"),m.__dict__)',
    'rows=m.inventory(); sessions=m.wts(); parent=os.getppid()',
    'assert parent==int(sys.argv[3]) and rows[os.getpid()][1]==parent',
    'assert sessions[os.getpid()][1]==sessions[parent][1]==int(sys.argv[4])',
    'assert any(name=="services.exe" and sid==0 for name,sid in sessions.values())',
    'print(json.dumps(dict(session=sessions[parent][1],sessionZeroProcesses=sum(sid==0 for _,sid in sessions.values()),'
      + 'pixInsightPids=sorted(pid for pid,(name,_) in rows.items() if name=="pixinsight.exe"),'
      + 'storedGuardianPidPresent=int(sys.argv[5]) in rows)))',
].join('\n');
const check = () => JSON.parse(execFileSync(python, ['-I','-S','-B','-c',py,
    path.join(coordination, 'coordinator.py'), hash(r4.get('coordinator.py')),
    String(process.pid), sessionText, String(active.coordinatorPid)],
    {encoding:'utf8', windowsHide:true, timeout:15000}));
const inventoryBefore = check();
let preflightOutcome;
try {
    const accepted = preflight({
        python, pythonSha256:pythonPin, nodeSha256:nodePin, window:{session},
    });
    preflightOutcome = {accepted:true, observed:accepted};
} catch (error) {
    preflightOutcome = {accepted:false, reason:error.message};
}
const inventoryAfter = check();
if (!fs.readFileSync(activePath).equals(activeRaw) ||
    JSON.stringify(inventoryBefore.pixInsightPids) !== JSON.stringify(inventoryAfter.pixInsightPids) ||
    inventoryBefore.storedGuardianPidPresent !== inventoryAfter.storedGuardianPidPresent) {
    throw Error('R4 or process state changed during read-only verification');
}
if (inventoryAfter.pixInsightPids.length && (preflightOutcome.accepted ||
    preflightOutcome.reason !== 'F06_RUN_PROCESS_INVENTORY')) {
    throw Error('Unexpected outcome for existing PixInsight');
}
const file = path.join(launcher, 'pacchetto-collaudo-v2','tools','scientific_transients',
    '_calibration_pair_operator_entry.py');
const testPolicyMatches = [...fs.readFileSync(file, 'ascii').matchAll(/^LAUNCHER_POLICY_HEX = "([0-9a-f]+)"$/gm)];
if (testPolicyMatches.length !== 1) throw Error('Unexpected fixture policy');
const testPolicy = JSON.parse(Buffer.from(testPolicyMatches[0][1],'hex'));
const independentTestPin = hash(Buffer.from('BKL051 v6 fixture only - not enrolled','utf8'));
if (testPolicy.trustSha256 !== independentTestPin) throw Error('Fixture pin differs');
let fixturePinAcceptedAsTrust;
try {
    readTrust(Buffer.from('BKL051 v6 fixture only - not enrolled','utf8'), independentTestPin);
    fixturePinAcceptedAsTrust = true;
} catch {
    fixturePinAcceptedAsTrust = false;
}
if (fixturePinAcceptedAsTrust) throw Error('Fixture literal admitted as trust');
console.log(JSON.stringify({
    schema:'BKL051_F06_PRODUCTION_READINESS_READ_ONLY_V1',
    launcherManifestSha256:manifestHash, launcherFilesVerified:24,
    canonicalCoordinatorFiles:[...r4.keys()], runtime:{nodePin,pythonPin},
    inventory:inventoryAfter, preflightOutcome,
    active:{sha256:hash(activeRaw),milestone:active.milestone,reservation:active.reservation},
    fixturePinAcceptedAsTrust, productionTrustSupplied:false,
    stage:'VERIFY_ONLY', admissionRequested:false,pixInsightStarted:false,
}, null, 2));
