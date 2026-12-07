/* One terminal exchange over the admitted Orion/M20 pipe. */
function bindM20Terminal(scope, startSha256, sha256, channel, assertLive) {
    const claimSchema = "BKL046_ZTF_M20_TERMINAL_CLAIM_V2";
    const receiptSchema = "BKL046_ZTF_M20_TERMINAL_RECEIPT_V2";
    const hex = /^[a-f0-9]{64}$/;
    const fields = ["operation","request","reservation","session","invocation","field","nonce","descriptorSha256"];
    function require(ok, code) { if (!ok) throw Error(code); }
    function wire(value) {
        if (typeof value !== "object" || value === null) return JSON.stringify(value);
        return "{"+Object.keys(value).sort().map(key=>JSON.stringify(key)+":"+wire(value[key])).join(",")+"}";
    }
    const identity = {};
    fields.forEach(key=>{ identity[key]=scope[key]; });
    require(identity.field==="M20" && hex.test(startSha256) && hex.test(identity.descriptorSha256)
        && /^[a-f0-9]{32}$/.test(identity.nonce) && Number.isSafeInteger(identity.session) &&
        identity.session>0 && fields.filter(key=>key!=="session").every(key=>
            typeof identity[key]==="string" && /^[\x21-\x7e]{1,128}$/.test(identity[key])),
        "M20_TERMINAL_JS_SCOPE");
    identity.continuationStartSha256=startSha256;
    const flags=["attempted","modelValid","unexpectedModelFile","treatmentPublished"];
    const bounds={before:80*1024**2,after:80*1024**2,console:8*1024**2};
    const outcomes=["NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW","INCONCLUSIVE_MISSING_ATTEMPT",
        "UNEXPECTED_REFERENCE_CHANGE","UNEXPECTED_TREATMENT_PUBLICATION","UNEXPECTED_MODEL_OUTCOME",
        "INCONCLUSIVE_MISSING_MODEL_OR_PUBLICATION_STATE","INCONCLUSIVE_MISSING_DIAGNOSTIC",
        "INCONCLUSIVE_FAILURE_REASON"];
    let claimPin=null, collected=false, used=false;
    function live() { require(assertLive()===true,"M20_TERMINAL_JS_LIVE"); }
    function submit(observed) {
        require(!used,"M20_TERMINAL_JS_REPLAY");
        used=true;
        live();
        const claim={...identity,schema:claimSchema,artifacts:{},
            startOrdinal:observed.startOrdinal,endOrdinal:observed.endOrdinal};
        require(Number.isSafeInteger(claim.startOrdinal) && Number.isSafeInteger(claim.endOrdinal)
            && 1<=claim.startOrdinal && claim.startOrdinal<claim.endOrdinal,"M20_TERMINAL_JS_ORDINALS");
        for (const key of flags) {
            require(typeof observed[key]==="boolean","M20_TERMINAL_JS_STATE");
            claim[key]=observed[key];
        }
        for (const role of Object.keys(bounds)) {
            const pin=observed.artifacts[role];
            require(pin && Number.isSafeInteger(pin.byteLength) && pin.byteLength>0
                && pin.byteLength<=bounds[role] && typeof pin.sha256==="string" && hex.test(pin.sha256)
                && typeof pin.objectId==="string" && /^ntfs:[0-9a-f]{16}:[0-9a-f]{32}$/.test(pin.objectId),
                "M20_TERMINAL_JS_ARTIFACT");
            claim.artifacts[role]={byteLength:pin.byteLength,sha256:pin.sha256,objectId:pin.objectId};
        }
        require(new Set(Object.values(claim.artifacts).map(pin=>pin.objectId)).size===3,
            "M20_TERMINAL_JS_ALIAS");
        const raw=wire(claim);
        claimPin=sha256(raw);
        require(hex.test(claimPin) && /^[\x20-\x7e]{1,2048}$/.test(raw),"M20_TERMINAL_JS_FRAME");
        channel.send(raw);
    }
    function accept(raw) {
        require(claimPin!==null&&!collected,"M20_TERMINAL_JS_RECEIPT_ORDER");
        collected=true;
        live();
        const value=JSON.parse(raw);
        require(outcomes.includes(value.outcome) &&
            raw===wire({...identity,schema:receiptSchema,claimSha256:claimPin,outcome:value.outcome}),
            "M20_TERMINAL_JS_RECEIPT_DIFFERS");
        const receiptSha256=sha256(raw);
        require(hex.test(receiptSha256),"M20_TERMINAL_JS_RECEIPT_HASH");
        live();
        channel.send(wire({...identity,schema:"BKL046_ZTF_M20_TERMINAL_RECEIPT_READ_V2",receiptSha256}));
        return value.outcome;
    }
    return Object.freeze({submit,accept});
}
if(typeof module!=="undefined"&&module.exports)module.exports={bindM20Terminal};
