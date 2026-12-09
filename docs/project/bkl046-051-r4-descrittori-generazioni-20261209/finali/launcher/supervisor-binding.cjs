'use strict';

const crypto = require('node:crypto');
const {key} = require('./authority.cjs');
const {makeGraphicalVerifier} = require('./graphical.cjs');
const {snapshot,files} = require('./graphical-evidence.cjs');

const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const isPin = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);
const sameScope = (a,b) => ['operation','reservation','parentPid','nativePid','nativeCreationFiletime','retainedIndexSha256']
    .every(field => a[field] === b[field]);

function bindSupervisor({supervisor, supervisorPublic, policy}, planSha256, readRetained, evidenceArchive) {
    const {publicKeySha256, imageSha256, entrySha256, session} = policy;
    if (![publicKeySha256,imageSha256,entrySha256,planSha256].every(isPin) ||
        typeof evidenceArchive?.archive!=='function'||typeof evidenceArchive.verify!=='function'||
        typeof readRetained!=='function'||!Number.isSafeInteger(session) || session <= 0 ||
        hash(key(supervisorPublic).export({format:'der',type:'spki'})) !== publicKeySha256 ||
        ![supervisor.identify,supervisor.capture,supervisor.close].every(fn => typeof fn === 'function'))
        throw Error('F06_SUPERVISOR_CONFIGURATION');
    const identify = supervisor.identify.bind(supervisor);
    const capture = supervisor.capture.bind(supervisor);
    const close = supervisor.close.bind(supervisor);
    const sessionNonce = crypto.randomBytes(16).toString('hex');
    let original, verifier, graphicalScope, captureUsed = false, closeUsed = false;

    async function verifyConsole(_request, current) {
        if (captureUsed) throw Error('F06_SUPERVISOR_CAPTURE_CONSUMED');
        captureUsed = true;
        original = Object.freeze({...current});
        const found = await identify(original);
        if (!found || found.pid !== original.nativePid ||
            found.creationFiletime !== original.nativeCreationFiletime ||
            found.session !== session || found.imageSha256 !== imageSha256)
            throw Error('F06_SUPERVISOR_ORIGINAL_WINDOW');
        const scope = {
            operation:original.operation,reservation:original.reservation,
            parentPid:original.parentPid,pid:found.pid,creationFiletime:found.creationFiletime,
            session,hwnd:found.hwnd,planSha256,sessionNonce,entrySha256,imageSha256
        };
        verifier = makeGraphicalVerifier({scope,supervisorPublic});
        graphicalScope=Object.freeze(scope);
        const request = verifier.issueReview();
        const retained=readRetained(original.retainedIndexSha256);
        const evidence=snapshot(await capture(Buffer.from(request),Buffer.from(retained)),files.capture);
        if (!isPin(original.retainedIndexSha256) || !Buffer.isBuffer(evidence?.resultReceipt) ||
            hash(evidence.resultReceipt)!==original.retainedIndexSha256||
            !evidence.resultReceipt.equals(retained)||!readRetained(original.retainedIndexSha256).equals(retained))
            throw Error('F06_SUPERVISOR_RETAINED_INDEX');
        const reviewed=verifier.acceptReview(evidence);
        evidenceArchive.archive('capture',request,evidence,graphicalScope);
        return Object.freeze({...reviewed,retainedIndexSha256:original.retainedIndexSha256});
    }

    async function observeNormalClose(current, recheck) {
        if (!verifier || !sameScope(current,original) || closeUsed)
            throw Error('F06_SUPERVISOR_CLOSE_SCOPE');
        const request = verifier.issueClose();
        const {expiresAtMs} = JSON.parse(request);
        closeUsed = true;
        let checked = false;
        const received = await close(Buffer.from(request), () => {
            if (checked) throw Error('F06_SUPERVISOR_CLOSE_CHECK_REPLAY');
            if (Date.now() >= expiresAtMs)
                throw Error('F06_SUPERVISOR_CLOSE_EXPIRED');
            evidenceArchive.verify('capture');
            readRetained(original.retainedIndexSha256);
            const permit = recheck();
            checked = true;
            return permit;
        });
        if (!checked) throw Error('F06_SUPERVISOR_CLOSE_CHECK_MISSING');
        const evidence=snapshot(received,files.close);
        const closed=verifier.acceptClose(evidence);
        evidenceArchive.archive('close',request,evidence,graphicalScope);
        return Object.freeze({...closed,retainedIndexSha256:original.retainedIndexSha256});
    }

    return Object.freeze({verifyConsole,observeNormalClose});
}

module.exports = {bindSupervisor};
