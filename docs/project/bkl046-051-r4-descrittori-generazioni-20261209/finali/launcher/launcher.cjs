'use strict';

const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const cp = require('node:child_process');
const coordination = require('./coordinator-binding.cjs');
const {makeAuthorityVerifier,readTrust} = require('./authority.cjs');
const {makeLifecycle} = require('./lifecycle.cjs');
const {bindSupervisor} = require('./supervisor-binding.cjs');
const {makeNativeSupervisor} = require('./native-supervisor.cjs');
const {makeGraphicalEvidenceWriter} = require('./graphical-evidence.cjs');
const {makeRetainedReader} = require('./retained-index.cjs');
const {readBoundPolicy,assertLedger} = require('./deployment-binding.cjs');
const {attachTransport,assertFreshJournal,claimJournals} = require('./original-parent-transport.cjs');
const {makeOperatorSession} = require('./operator-session.cjs');

const operation = '05664aa9514d4debb235d72284e00693';
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const pin = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);
const ordinaryPath = value => typeof value === 'string' && path.isAbsolute(value);

function verifyFile(file, expected) {
    if (!ordinaryPath(file) || !pin(expected)) throw Error('F06_DEPLOYMENT_FILE_PIN');
    const raw=fs.readFileSync(file);
    if (hash(raw)!==expected) throw Error('F06_DEPLOYMENT_FILE_PIN');
    return raw;
}

function configure({deployment, authorityBytes, ...extra}) {
    if (Object.keys(extra).length) throw Error('F06_DEPLOYMENT_UNEXPECTED_OVERRIDE');
    const {python, pythonSha256, nodeSha256, loader, bootstrapEntrySha256, loaderSha256, bootstrap, bootstrapSha256,
           manifest, manifestSha256, prepare, subjectSha256, trustSha256,
           execution, grantLedger, nativeDiagnostic, window} = deployment;
    if (process.env.COMPUTERNAME?.toUpperCase() !== 'DSG-SHARED' ||
        prepare?.command !== 'PREPARE' || !Number.isSafeInteger(prepare.budgetSeconds) ||
        prepare.budgetSeconds <= 0 ||
        ![execution, grantLedger, nativeDiagnostic].every(ordinaryPath) ||
        ![bootstrapEntrySha256, loaderSha256, manifestSha256, bootstrapSha256].every(pin) ||
        typeof loader !== 'string' || hash(Buffer.from(loader)) !== bootstrapEntrySha256)
        throw Error('F06_DEPLOYMENT_CONFIGURATION');

    const material = {};
    for (const name of ['trust','arb','rq','owner','verifier']) {
        const value = authorityBytes?.[name];
        if (!Buffer.isBuffer(value) || value.length === 0 || value.length > 65536)
            throw Error('F06_DEPLOYMENT_AUTHORITY_BYTES');
        material[name] = Buffer.from(value);
    }
    const argv = Object.freeze([python, '-I', '-S', '-B', '-c', loader, bootstrap,
        bootstrapSha256, manifest, manifestSha256]);
    const pinnedFiles = [[process.execPath,nodeSha256],[python,pythonSha256],
        [bootstrap,bootstrapSha256],[manifest,manifestSha256],
        [prepare.planPath,prepare.planSha256],[prepare.approvalPath,prepare.approvalSha256]];
    const checkFiles = () => {
        for (const [file, digest] of pinnedFiles) verifyFile(file,digest);
        const boot=JSON.parse(verifyFile(manifest,manifestSha256));
        if (boot.protocol!=='DSG_NATIVE_BOOTSTRAP_MANIFEST_V1'||
            boot.entrySha256!==bootstrapEntrySha256||boot.loaderSha256!==loaderSha256||
            boot.bootstrapSha256!==bootstrapSha256||boot.pythonExecutableSha256!==pythonSha256||
            typeof boot.pythonExecutable!=='string'||
            path.normalize(boot.pythonExecutable).toLowerCase()!==path.normalize(python).toLowerCase())
            throw Error('F06_DEPLOYMENT_BOOTSTRAP_BINDING');
        verifyFile(boot.loaderPath,loaderSha256);
        const binding=readBoundPolicy(boot,{...material,trustSha256,grantLedger});
        assertLedger(binding);
        return binding;
    };
    const writeNew = (file,data) => fs.writeFileSync(file,data,{flag:'wx'});
    const context = {
        fs, crypto, cp, require, execution, writeNew, invocation:{argv}, subjectSha256, commonAuthority:deployment.commonAuthority,
        draft:{operationRef:operation},releaseGrantSha256:hash(material.owner),
        readNativeDiagnostic() {
            try { return JSON.parse(fs.readFileSync(nativeDiagnostic,'utf8')); }
            catch (error) { if (error.code === 'ENOENT') return null; throw error; }
        }
    };
    const authorize = makeAuthorityVerifier({
        trustRaw:material.trust, arbRaw:material.arb, rqRaw:material.rq,
        ownerRaw:material.owner, subjectSha256, trustSha256, operation,
        planSha256:prepare.planSha256, approvalSha256:prepare.approvalSha256,
        readLiveReservation:() => coordination.assertLive(context).value
    });

    const trustedSupervisor = readTrust(material.trust,trustSha256).supervisorPublic;
    if (![window?.script,window?.consoleScript].every(ordinaryPath) || !Number.isSafeInteger(window.session) || window.session <= 0)
        throw Error('F06_DEPLOYMENT_WINDOW_CONFIGURATION');
    const session = window.session;
    const graphical = makeNativeSupervisor({script:window.script,consoleScript:window.consoleScript,directory:execution,
        supervisorPublic:trustedSupervisor,session,
        liveBinding() {
            const grant = coordination.authorityGrant(context,context.reservation);
            const identity = context.reservation.identity;
            return {operation:grant.operation,reservation:grant.reservation,parentPid:identity.pid,
                callerPid:identity.callerPid,parentCreationFiletime:identity.creationFiletime,
                guardianPid:grant.guardianPid,acquiredSha256:grant.activeSha256,
                originalSha256:grant.originalSha256,session,
                imageSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943'};
        }});
    const readRetained=makeRetainedReader({operation,planPath:prepare.planPath,planSha256:prepare.planSha256});
    const evidenceArchive=makeGraphicalEvidenceWriter(execution);
    const {verifyConsole,observeNormalClose} = bindSupervisor(graphical,prepare.planSha256,readRetained,evidenceArchive);
    return makeLifecycle({
        operation, prepare, context, coordination, authorityBytes:material, attachTransport,
        claimJournal:()=>claimJournals(execution),
        makeSession:makeOperatorSession, verifyConsole, observeNormalClose,
        makeEvidenceManifest:journal=>({...evidenceArchive.custodyManifest(),journal}),
        record: row => fs.appendFileSync(path.join(execution,'launcher-events.jsonl'),JSON.stringify(row)+'\n'),
        verifyAuthority(request) {
            const permit = authorize(request);
            if (request.action === 'ACQUIRE') {
                const ledger=checkFiles();
                coordination.verifyInstalled(context);
                assertFreshJournal(execution);
                // Keep the receipt on a persistent deployment volume even when
                // admission fails. Different executions share the same ledger.
                if (permit.expiresAtMs <= Date.now()) throw Error('F06_DEPLOYMENT_GRANT_EXPIRED');
                const grant = hash(material.owner);
                fs.writeFileSync(path.join(ledger.path,grant+'.json'),
                    JSON.stringify({grant,operation,subjectSha256}),{flag:'wx',flush:true});
                assertLedger(ledger);
            }
            return permit;
        },
        spawnParent(journals) {
            checkFiles();
            journals.verify();
            return cp.spawn(argv[0],argv.slice(1),{cwd:execution,windowsHide:true,
                stdio:['pipe','pipe','pipe','pipe','pipe']});
        }
    });
}

module.exports = {configure};
