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

/* Connects the PJSR components to a qualified parent without launching PixInsight. */
"use strict";

const SCIENCE_FAMILY = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC";
const INPUT_PINS = Object.freeze({
    Orion: "1c35d7126f8d6ea9f283d238ceaf8c21752c74e228a72498a619a33af0dc72ee",
    M20: "895e8de4205e0fef17169a02d806494a770008f81b6bd631a5f482d4d627cb79"
});

function ztfRequire(value, code) {
    if (!value) throw new Error(code);
}

function bindZtfPjsrAttempt(plan, library, parent) {
    const scope = Object.freeze({...plan.scope});
    const digest = /^[a-f0-9]{64}$/;
    ztfRequire(scope.operation === SCIENCE_FAMILY && digest.test(scope.subjectSha256) &&
        digest.test(plan.launchDescriptorSha256) && /^[a-f0-9]{32}$/.test(plan.nonce) &&
        /^[0-9a-f]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(scope.reservation) &&
        typeof scope.request === "string" && /^[\x21-\x7e]{1,128}$/.test(scope.request) &&
        Number.isSafeInteger(scope.session) && scope.session>0 &&
        ["Orion","M20"].every(field => {
            const next = plan.fields[field];
            return next && /^[\x21-\x7e]{1,128}$/.test(next.invocation) && next.spfc &&
                next.spfc.inputFitsSha256 === INPUT_PINS[field] && next.spfc.reference &&
                next.spfc.reference.input.sha256 === INPUT_PINS[field];
        }) && plan.fields.Orion.invocation !== plan.fields.M20.invocation,
        "ZTF_PJSR_LAUNCH_BINDING");
    const fields = Object.freeze({
        Orion: Object.freeze({...plan.fields.Orion,spfc:Object.freeze({...plan.fields.Orion.spfc})}),
        M20: Object.freeze({...plan.fields.M20,spfc:Object.freeze({...plan.fields.M20.spfc})})
    });
    const orion = Object.freeze({
        descriptorSha256:plan.launchDescriptorSha256,nonce:plan.nonce,operation:scope.operation,
        request:scope.request,reservation:scope.reservation,session:scope.session,
        field:"Orion",invocation:fields.Orion.invocation
    });
    const gaiaPlan = plan.gaiaCones;
    const gaiaFiles = Object.freeze(Array.from(plan.gaiaDatabasePaths));
    const endpoint = plan.endpoint;
    let used = false, channel = null, consent = null;
    const hashAscii=raw=>parent.hashAscii(raw);

    function live(field) {
        ztfRequire(parent.assertCurrentAdmission(scope) === true,"ZTF_PJSR_ADMISSION_LOST");
        if (field === "M20") {
            ztfRequire(consent !== null && parent.assertM20Continuation(scope,consent) === true,
                "ZTF_PJSR_M20_CONTINUATION_LOST");
        }
    }

    function finish(field, progress) {
        live(field);
        return progress;
    }

    function close() {
        if (channel === null) return;
        const assigned = channel;
        channel = null;
        assigned.close();
    }

    return function execute() {
        ztfRequire(!used,"ZTF_PJSR_ATTEMPT_REPLAY");
        used=true;
        live(null);
        ztfRequire(parent.assertPinnedInputs(scope,plan) === true,"ZTF_PJSR_INPUTS_UNVERIFIED");
        const ops = {
            assertCurrentAdmission(proposed) {
                return proposed.subjectSha256===scope.subjectSha256 &&
                    proposed.request===scope.request && proposed.reservation===scope.reservation &&
                    parent.assertCurrentAdmission(scope)===true;
            },
            captureGaia() {
                live(null);
                const result=library.captureGaia(parent.gaiaClass(),gaiaPlan,gaiaFiles,()=>{
                    live(null);
                    return true;
                });
                live(null);
                return finish(null,parent.attestGaia(scope,result));
            },
            runSpfc(_,arg) {
                const {field,filter,qe}=arg;
                live(field);
                const descriptor=fields[field].spfc;
                ztfRequire(descriptor.grayFilterName===filter && descriptor.deviceQECurveName===qe,
                    "ZTF_PJSR_EFFECTIVE_PROFILE_REQUEST_DIFFERS");
                const capture=library.captureSpfc(descriptor,parent.spfcHooks(scope,field,descriptor));
                live(field);
                return finish(field,parent.attestSpfc(scope,field,capture));
            },
            verifyIdentity(_,arg) {
                live(arg.field);
                return finish(arg.field,parent.attestIdentityExport(scope,arg));
            },
            tryMgc(_,arg) {
                const field=arg.field;
                live(field);
                const item=parent.modelDescriptor(scope,arg);
                ztfRequire(item && item.atlasSha256===arg.atlasSha256 && item.step.grayMARSFilter===arg.channel &&
                    parent.assertModelReference(scope,arg,item)===true, "ZTF_PJSR_MODEL_REFERENCE_DIFFERS");
                const capture=library.invokeModel(item,parent.mgcHooks(scope,field,item));
                live(field);
                return finish(field,parent.attestModelAttempt(scope,arg,capture));
            },
            applyModelToCopy(_,arg) {
                live("Orion");
                const assembled=parent.orionWorkingCopy(scope,arg);
                const product=library.applyOrion({...scope,field:"Orion"},assembled.objects,assembled.hooks);
                live("Orion");
                return finish("Orion",parent.attestTreatment(scope,arg,product));
            },
            verifyOrionCustody(_,artifacts) {
                live("Orion");
                ztfRequire(parent.assertOrionReadyForPublication(scope,artifacts)===true,
                    "ZTF_PJSR_ORION_NOT_IN_CUSTODY");
                channel=library.openLocalPipe(endpoint);
                const waitProof=library.bindOrionPublication(orion,
                    {send:raw=>channel.send(raw),sha256:hashAscii})(artifacts);
                const proof=channel.receiveAcceptance();
                live("Orion");
                channel.send(waitProof(proof));
                const continuation=library.bindM20Continuation(orion,fields.M20.invocation,hashAscii(proof),
                    artifacts.treatment.sha256,hashAscii);
                const read=channel.receiveAcceptance();
                live("Orion");
                channel.send(continuation.receiveGrant(read));
                const start=channel.receiveAcceptance();
                live("Orion");
                ztfRequire(continuation.receiveStart(start)===true,"ZTF_PJSR_M20_START_UNVERIFIED");
                consent=Object.freeze({invocation:fields.M20.invocation,startSha256:hashAscii(start)});
                live("M20");
                return finish("M20",parent.attestOrion(scope,artifacts,consent));
            },
            verifyM20Diagnostic(_,arg) {
                live("M20");
                const capture=parent.collectM20(scope,arg,consent);
                live("M20");
                const {claim,console:consolePin,after}=capture;
                const samePin=(first,second)=>first && second && first.sha256===second.sha256 &&
                    first.byteLength===second.byteLength && first.objectId===second.objectId;
                ztfRequire(samePin(claim.artifacts.before,arg.baseline) &&
                    samePin(claim.artifacts.after,after) && samePin(claim.artifacts.console,consolePin) &&
                    claim.attempted===arg.attempt.attempted &&
                    claim.modelValid===arg.attempt.validModel &&
                    claim.treatmentPublished===arg.attempt.treatmentPublished,
                    "ZTF_PJSR_M20_CAPTURE_DIFFERS");
                const terminal=bindM20Terminal({...orion,field:"M20",invocation:fields.M20.invocation},
                    consent.startSha256,hashAscii,channel,()=>{live("M20");return true;});
                terminal.submit(claim);
                live("M20");
                const outcome=terminal.accept(channel.receiveAcceptance());
                const qualified=outcome==="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW";
                return finish("M20",{...scope,field:"M20",console:consolePin,after,outcome,
                    nativeReason:qualified?"NO_ATLAS_COVERAGE":null,reasonIndependentlyVerified:qualified});
            }
        };
        try {
            const result=library.buildStages(scope,ops)();
            live("M20");
            close();
            return result;
        } catch (originalError) {
            try { close(); } catch (_) { /* Preserve the original stage failure. */ }
            throw originalError;
        }
    };
}

if (typeof module !== "undefined" && module.exports)
    module.exports = {bindZtfPjsrAttempt};