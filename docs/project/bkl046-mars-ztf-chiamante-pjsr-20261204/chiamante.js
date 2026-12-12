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
                const result=library.captureGaia(parent.gaiaClass(),gaiaPlan,gaiaFiles);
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
                const hashAscii=raw=>parent.hashAscii(raw);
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
                const observed=parent.attestM20(scope,arg,consent);
                live("M20");
                return observed;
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