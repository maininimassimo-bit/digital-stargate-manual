"use strict";

const crypto=require("node:crypto");
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const pin=/^[a-f0-9]{64}$/;
const operation="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC";
const expectedOutcome="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW";

function canonical(value) {
    if (value===null || typeof value!=="object") return JSON.stringify(value);
    if (Array.isArray(value)) return "["+value.map(canonical).join(",")+"]";
    return "{"+Object.keys(value).sort().map(key=>JSON.stringify(key)+":"+canonical(value[key])).join(",")+"}";
}
function requireValue(condition,reason) { if(!condition) throw Error(reason); }
function decode(raw,cap) {
    requireValue(typeof raw==="string" && raw.length>0 && raw.length<=cap &&
        /^[\x20-\x7e]+$/.test(raw),"M20_READER_BOUNDS");
    const result=JSON.parse(raw);
    requireValue(result && typeof result==="object" && !Array.isArray(result) && canonical(result)===raw,
        "M20_READER_CANONICAL");
    return result;
}
function exactFields(value,keys,reason) {
    requireValue(value && typeof value==="object" && Object.keys(value).sort().join()===keys.sort().join(),reason);
}
function match(value,expected,reason) {
    requireValue(Object.keys(expected).every(key=>value[key]===expected[key]),reason);
}

function bindTerminalReader(readCustodied,{packetSha256,closeScope,originalProcess,invocation,assertCurrent}) {
    requireValue(typeof readCustodied==="function" && typeof assertCurrent==="function" && pin.test(packetSha256) &&
        closeScope.operation===operation && pin.test(closeScope.bindingSha256) &&
        pin.test(closeScope.descriptorSha256) && /^[a-f0-9]{32}$/.test(closeScope.nonce) &&
        typeof invocation==="string" && invocation.length>0 &&
        Number.isSafeInteger(originalProcess.pid) && originalProcess.pid>0 &&
        /^[1-9][0-9]{0,19}$/.test(originalProcess.creationFiletime) &&
        originalProcess.session===closeScope.session,"M20_READER_CONFIGURATION");
    const scope=Object.freeze({...closeScope});
    const original=Object.freeze({...originalProcess});
    const sameScope={operation,request:scope.request,reservation:scope.reservation,session:scope.session,
        nonce:scope.nonce,descriptorSha256:scope.descriptorSha256,invocation,field:"M20"};
    function live(){
        requireValue(assertCurrent(scope,original)===true,"M20_READER_ADMISSION_LOST");
    }
    return function readTerminal() {
        live();
        const raw=readCustodied(scope,original);
        requireValue(typeof raw==="string" && raw.length<=12288 && hash(raw)===packetSha256,"M20_READER_PACKET_PIN");
        const packet=decode(raw,12288);
        exactFields(packet,["schema","pid","creationFiletime","session","continuation","claim","receipt","readback","signedBindingSha256"],
            "M20_READER_PACKET_SCHEMA");
        match(packet,{schema:"BKL046_ZTF_M20_PARENT_TRANSCRIPT_V3",pid:original.pid,
            creationFiletime:original.creationFiletime,session:original.session},"M20_READER_ORIGINAL");
        match(packet,{signedBindingSha256:scope.bindingSha256},"M20_READER_SIGNED_PLAN");
        const continuation=decode(packet.continuation,2048);
        match(continuation,{...sameScope,sequence:2,schema:"BKL046_ZTF_M20_CONTINUATION_START_V1"},"M20_READER_CONTINUATION");
        requireValue(["orionProofSha256","treatmentSha256","grantSha256"].every(key=>pin.test(continuation[key])),
                     "M20_READER_CONTINUATION_DIGESTS");
        const continuationStartSha256=hash(packet.continuation);
        const common={...sameScope,continuationStartSha256};
        const claim=decode(packet.claim,2048);
        exactFields(claim,[...Object.keys(common),"schema","attempted","modelValid","unexpectedModelFile",
            "treatmentPublished","startOrdinal","endOrdinal","artifacts"],"M20_READER_CLAIM_SCHEMA");
        match(claim,{...common,schema:"BKL046_ZTF_M20_TERMINAL_CLAIM_V2"},"M20_READER_CLAIM");
        const limits={before:80*1024**2,after:80*1024**2,console:8*1024**2};
        exactFields(claim.artifacts,Object.keys(limits),"M20_READER_ARTIFACTS");
        for (const [role,limit] of Object.entries(limits)) {
            const item=claim.artifacts[role];
            exactFields(item,["objectId","byteLength","sha256"],"M20_READER_ARTIFACT_PIN");
            requireValue(typeof item.objectId==="string" && /^ntfs:[0-9a-f]{16}:[0-9a-f]{32}$/.test(item.objectId) &&
                Number.isSafeInteger(item.byteLength) && item.byteLength>0 && item.byteLength<=limit &&
                typeof item.sha256==="string" && pin.test(item.sha256),"M20_READER_ARTIFACT_PIN");
        }
        const {before,after,console:consolePin}=claim.artifacts;
        requireValue(new Set([before.objectId,after.objectId,consolePin.objectId]).size===3,
            "M20_READER_ARTIFACT_ALIAS");
        requireValue(before.sha256===after.sha256 && before.byteLength===after.byteLength,
            "M20_READER_SNAPSHOT_DIFFERS");
        const receipt=decode(packet.receipt,2048);
        exactFields(receipt,[...Object.keys(common),"schema","claimSha256","outcome"],"M20_READER_RECEIPT_SCHEMA");
        match(receipt,{...common,schema:"BKL046_ZTF_M20_TERMINAL_RECEIPT_V2",claimSha256:hash(packet.claim)},
              "M20_READER_RECEIPT");
        requireValue(receipt.outcome===expectedOutcome && claim.attempted===true && claim.modelValid===false &&
            claim.unexpectedModelFile===false && claim.treatmentPublished===false,"M20_READER_TERMINAL_OUTCOME");
        const receiptSha256=hash(packet.receipt);
        const readback=decode(packet.readback,2048);
        exactFields(readback,[...Object.keys(common),"schema","receiptSha256"],"M20_READER_READBACK_SCHEMA");
        match(readback,{...common,schema:"BKL046_ZTF_M20_TERMINAL_RECEIPT_READ_V2",receiptSha256},
              "M20_READER_READBACK");
        live();
        return Object.freeze({...scope,receiptSha256,receiptReadSha256:hash(packet.readback),continuationStartSha256,
            readbackVerified:true,outcome:receipt.outcome});
    };
}
module.exports={bindTerminalReader};
