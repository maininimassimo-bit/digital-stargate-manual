'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {makeWindowRunner, scriptSha256} = require('./window-runner.cjs');
const {key, signed} = require('./authority.cjs');

const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const windowIdentity = ['pid','creationFiletime','session','hwnd'];
const write = (file, raw) => fs.writeFileSync(file,raw,{flag:'wx',flush:true});

function decodeBytes(value, limit) {
    if (typeof value !== 'string' || value.length > Math.ceil(limit/3)*4)
        throw Error('F06_NATIVE_REVIEW_BYTES');
    const raw = Buffer.from(value,'base64');
    if (!raw.length || raw.length > limit || raw.toString('base64') !== value)
        throw Error('F06_NATIVE_REVIEW_BYTES');
    return raw;
}

async function readReply(file, expiresAtMs) {
    while (Date.now() < expiresAtMs) {
        try {
            const info = fs.lstatSync(file);
            if (!info.isFile() || info.nlink !== 1 || info.size < 1 || info.size > 200000)
                throw Error('F06_NATIVE_REVIEW_FILE');
            const raw = fs.readFileSync(file);
            if (raw.length !== info.size || Date.now() >= expiresAtMs)
                throw Error('F06_NATIVE_REVIEW_STALE');
            return JSON.parse(raw);
        } catch (error) {
            if (error.code !== 'ENOENT') throw error;
        }
        await new Promise(resolve=>setTimeout(resolve,100));
    }
    throw Error('F06_NATIVE_REVIEW_STALE');
}

function bindWindowEvidence({runner, directory, supervisorPublic, liveBinding}) {
    const reviewer = key(supervisorPublic);
    const file = name => path.join(directory,name);
    let original, observed, frame;
    function windowSpec(scope) {
        const live = liveBinding();
        if (live.operation !== scope.operation || live.reservation !== scope.reservation ||
            live.parentPid !== scope.parentPid)
            throw Error('F06_NATIVE_SUPERVISOR_LEASE');
        return {...live,pid:scope.nativePid,creationFiletime:scope.nativeCreationFiletime};
    }
    function assertRequest(ticket,kind) {
        const request = JSON.parse(ticket);
        if (request.kind !== kind || request.operation !== original.operation ||
            request.reservation !== original.reservation || request.parentPid !== original.parentPid ||
            !windowIdentity.every(name=>request[name] === observed[name]) ||
            !Number.isSafeInteger(request.expiresAtMs) || request.expiresAtMs <= Date.now())
            throw Error('F06_NATIVE_SUPERVISOR_REQUEST');
        return request;
    }
    function checkPacket(packet, protocol, requestSha256) {
        const body = signed(packet,reviewer);
        if (body.protocol !== protocol || body.requestSha256 !== requestSha256)
            throw Error('F06_NATIVE_SUPERVISOR_PACKET');
    }
    return Object.freeze({
        identify(scope) {
            original = scope;
            // Identify is read-only. The signed challenge is issued once HWND is known.
            const spec = windowSpec(scope);
            observed = runner.identify({...spec,request:hash(Buffer.from(JSON.stringify(spec)))});
            return {...observed,imageSha256:spec.imageSha256};
        },
        async capture(ticket,resultReceipt) {
            const request = assertRequest(ticket,'REVIEW');
            const requestSha256 = hash(ticket);
            const snap = runner.capture({...windowSpec(original),request:requestSha256});
            if (!windowIdentity.every(name=>snap.observed[name] === observed[name]) ||
                snap.observed.request !== requestSha256 || snap.observed.reservation !== request.reservation)
                throw Error('F06_NATIVE_SUPERVISOR_CAPTURE');
            frame = Buffer.from(snap.frame);
            const {content, ...readback} = runner.readConsole(requestSha256);
            if (!windowIdentity.every(name=>readback[name] === observed[name]) ||
                readback.request !== requestSha256 || readback.operation !== original.operation ||
                readback.reservation !== request.reservation ||
                !['UIA_TEXT_PATTERN','UIA_VALUE_PATTERN'].includes(readback.method) ||
                typeof content !== 'string' || Buffer.byteLength(content) > 65536 || !content.trim())
                throw Error('F06_NATIVE_SUPERVISOR_CONSOLE');
            const console = Buffer.from(content);
            const windowBinding = Buffer.from(JSON.stringify({...observed,consoleReadback:readback}));
            write(file('operator-review-frame.png'),frame);
            write(file('operator-review-console.txt'),console);
            write(file('operator-review-console-binding.json'),Buffer.from(JSON.stringify(readback)));
            write(file('operator-review-window.json'),windowBinding);
            write(file('operator-review-retained-index.json'),resultReceipt);
            write(file('operator-review-request.json'),ticket);
            const reply = await readReply(file('operator-review-response.json'),request.expiresAtMs);
            const packet = decodeBytes(reply.packet,65536);
            if (Object.keys(reply).join(',') !== 'packet')
                throw Error('F06_NATIVE_UNEXPECTED_REVIEW_PAYLOAD');
            checkPacket(packet,'DSG_BKL051_F06_UI_REVIEW_V1',requestSha256);
            return {packet,console,frame,windowBinding,resultReceipt};
        },
        async close(ticket,recheck) {
            const request = assertRequest(ticket,'CLOSE');
            const requestSha256 = hash(ticket);
            if (!frame) throw Error('F06_NATIVE_SUPERVISOR_CAPTURE_MISSING');
            windowSpec(original);
            const {expiresAtMs} = recheck();
            const result = runner.close({reservation:request.reservation,request:requestSha256,
                frameSha256:hash(frame),expiresMs:Math.min(expiresAtMs,request.expiresAtMs)});
            const {action, ...observation} = result;
            if (!windowIdentity.every(name=>observation[name] === observed[name]) ||
                observation.request !== requestSha256 || observation.reservation !== request.reservation ||
                observation.closePosted !== true || observation.windowAbsent !== true ||
                observation.originalHandleSignaled !== true || observation.exitCode !== 0 ||
                !Buffer.isBuffer(action) || !action.length)
                throw Error('F06_NATIVE_SUPERVISOR_CLOSE_RESULT');
            const afterState = Buffer.from(JSON.stringify({...observation,requestSha256}));
            write(file('operator-close-action.json'),action);
            write(file('operator-close-observation.json'),afterState);
            write(file('operator-close-request.json'),ticket);
            const reply = await readReply(file('operator-close-response.json'),request.expiresAtMs);
            const packet = decodeBytes(reply.packet,65536);
            checkPacket(packet,'DSG_BKL051_F06_UI_CLOSE_V1',requestSha256);
            return {packet,beforeFrame:frame,action,afterState};
        }
    });
}

function makeNativeSupervisor({script,consoleScript,directory,supervisorPublic,liveBinding,session}) {
    const runner = makeWindowRunner({script,consoleScript,directory});
    return Object.freeze({supervisorPublic,
        policy:Object.freeze({session,entrySha256:scriptSha256,
            imageSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
            publicKeySha256:hash(key(supervisorPublic).export({format:'der',type:'spki'}))}),
        supervisor:bindWindowEvidence({runner,directory,supervisorPublic,liveBinding})});
}
module.exports = {makeNativeSupervisor,bindWindowEvidence};
