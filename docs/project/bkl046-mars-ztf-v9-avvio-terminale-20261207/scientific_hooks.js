"use strict";

function bindZtfScientificHooks(parent,library,plan,options){
    const scope=Object.freeze({...plan.scope});
    const {operation,request,reservation,session}=scope;
    const wireScope=Object.freeze({operation,request,reservation,session});
    const fields=["Orion","M20"];
    const {gaiaPin,spfcPins,marsPins,otherEndpoints,artifactIO}=options;
    const sha=text=>new CryptographicHash(CryptographicHash.SHA256)
        .hash(ByteArray.stringToUTF8(text)).toHex();
    const hex=/^[a-f0-9]{64}$/;
    const atlas="ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19";
    function need(ok,reason){
        if(!ok)throw Error(reason);
    }
    function exact(left,right){
        return left && Object.keys(left).length===Object.keys(right).length &&
            Object.keys(right).every(key=>left[key]===right[key]);
    }
    function samePin(left,right){
        return left && right && left.objectId===right.objectId && left.sha256===right.sha256 &&
            left.byteLength===right.byteLength;
    }
    need(typeof options.m20Allowed==="function",
        "ZTF_SCIENCE_HOOK_VERIFIERS");
    const endpoints=[plan.endpoint,plan.xspdEndpoint,...otherEndpoints,gaiaPin.endpoint,
        ...fields.map(field=>spfcPins[field].endpoint),...fields.map(field=>marsPins[field].endpoint)];
    need(new Set(endpoints).size===endpoints.length,"ZTF_SCIENCE_HOOK_PIPE_ALIAS");
    need(options.root.endsWith("/"+reservation) &&
        fields.every(field=>/^[\x21-\x7e]{1,128}$/.test(plan.fields[field].invocation)) &&
        plan.fields.Orion.invocation!==plan.fields.M20.invocation,"ZTF_SCIENCE_HOOK_SCOPE");

    const states=new Map();
    const transports=[];
    function live(proposed,field){
        return exact(proposed,scope) && parent.assertCurrentAdmission(scope)===true &&
            (field!=="M20" || options.m20Allowed(scope,plan.fields.M20.invocation)===true);
    }
    const gaia=bindNativeGaiaHooks(scope,plan.nonce,gaiaPin,library,live);
    for(const field of fields){
        const {spfc,invocation}=plan.fields[field];
        const prefix=options.root+"/stage-"+(field==="Orion"?"1":"2")+"-";
        need(spfc.field===field && hex.test(spfc.inputFitsSha256) &&
            spfc.outputXisf===prefix+"calibrated.xisf","ZTF_SCIENCE_SPFC_PLAN");
        const spfcWire={...wireScope,subjectSha256:scope.subjectSha256};
        const spfcScope={...spfcWire,field,inputSha256:spfc.inputFitsSha256};
        const spfcTransport=bindSpfcSupervisorTransport(spfcPins[field],plan.nonce,field,library,
            proposed=>exact(proposed,spfcScope) && live(scope,field));
        const marsScope={...wireScope,field,invocation};
        const marsTransport=bindScientificSupervisorTransport(marsPins[field],plan.nonce,field,library,
            proposed=>exact(proposed,marsScope) && live(scope,field),"MARS");
        const spfcHooks=bindNativeSpfcHooks(spfcWire,field,spfc,spfcTransport);
        const marsHooks=bindNativeMarsHooks(marsScope,field,marsTransport,artifactIO);
        transports.push(spfcTransport,marsTransport);
        states.set(field,{field,spfc,spfcHooks,marsScope,marsHooks,prefix,spfcStarted:false,
            spfcProof:null,spfcAccepted:false,modelStarted:false,descriptor:null,marsProof:null,marsAccepted:false});
    }

    function stateFor(proposed,field){
        const state=states.get(field);
        need(state && live(proposed,field),"ZTF_SCIENCE_HOOK_ADMISSION");
        return state;
    }
    const methods={
        hashAscii:sha,
        gaiaClass:gaia.gaiaClass,
        attestGaia:gaia.attestGaia,
        spfcHooks(proposed,field,descriptor){
            const state=stateFor(proposed,field);
            need(!state.spfcStarted && descriptor===state.spfc,"ZTF_SCIENCE_SPFC_DESCRIPTOR");
            state.spfcStarted=true;
            const hooks=state.spfcHooks;
            return Object.freeze({...hooks,publishSpfcObservation(item,hold,observation){
                need(state.spfcProof===null,"ZTF_SCIENCE_SPFC_REPLAY");
                const proof=hooks.publishSpfcObservation(item,hold,observation);
                state.spfcProof=Object.freeze({...proof,baseline:Object.freeze({...proof.baseline})});
                return state.spfcProof;
            }});
        },
        attestSpfc(proposed,field,capture){
            const state=stateFor(proposed,field);
            need(state.spfcProof!==null && state.spfcProof===capture && !state.spfcAccepted &&
                verifyZtfSpfcReadback(state.spfc,capture)===true,
                "ZTF_SCIENCE_SPFC_READBACK");
            state.spfcAccepted=true;
            return Object.freeze({...scope,field,stage:"POST_SPFC_BEFORE_MGC",
                activeFilter:state.spfc.grayFilterName,activeQe:state.spfc.deviceQECurveName,
                verifiedDnMapping:true,effectiveResponseVerified:true,baseline:Object.freeze({...capture.baseline})});
        },
        modelDescriptor(proposed,arg){
            const state=stateFor(proposed,arg.field);
            need(state.spfcAccepted && !state.modelStarted && samePin(arg.baseline,state.spfcProof.baseline) &&
                arg.atlasSha256===atlas && arg.channel==="R","ZTF_SCIENCE_MARS_BASELINE");
            state.modelStarted=true;
            const item=state.marsHooks.modelDescriptor(arg.baseline);
            need(exact(item.scope,state.marsScope) && item.atlasSha256===atlas && item.step.grayMARSFilter==="R" &&
                item.inputXisf===state.spfc.outputXisf && item.outputXisf===state.prefix+"model.xisf",
                "ZTF_SCIENCE_MARS_DESCRIPTOR");
            state.descriptor=item;
            return item;
        },
        assertModelReference(proposed,arg,item){
            const state=stateFor(proposed,arg.field);
            return item===state.descriptor && item!==null && samePin(arg.baseline,state.spfcProof.baseline);
        },
        mgcHooks(proposed,field,item){
            const state=stateFor(proposed,field);
            need(item===state.descriptor && item!==null,"ZTF_SCIENCE_MARS_DESCRIPTOR");
            const hooks=state.marsHooks;
            return Object.freeze({...hooks,publishMgcEvidence(descriptor,observation){
                need(state.marsProof===null,"ZTF_SCIENCE_MARS_REPLAY");
                const proof=hooks.publishMgcEvidence(descriptor,observation);
                state.marsProof=Object.freeze({...proof,source:Object.freeze({...proof.source}),
                    model:proof.model ? Object.freeze({...proof.model}) : null});
                return state.marsProof;
            }});
        },
        attestModelAttempt(proposed,arg,capture){
            const state=stateFor(proposed,arg.field);
            need(capture!==null && capture===state.marsProof && !state.marsAccepted && capture.field===arg.field &&
                samePin(arg.baseline,capture.source) && samePin(arg.baseline,state.spfcProof.baseline) &&
                capture.atlasSha256===atlas && capture.channel==="R" && capture.attempted===true &&
                capture.treatmentPublished===false,"ZTF_SCIENCE_MARS_READBACK");
            state.marsAccepted=true;
            return Object.freeze({...capture,...scope,field:arg.field});
        }
    };
    return Object.freeze({
        parent:Object.create(parent,Object.fromEntries(Object.entries(methods).map(([name,value])=>[name,{value}]))),
        close(){
            let failure;
            for(const transport of transports){
                try{transport.close();}catch(error){if(!failure)failure=error;}
            }
            if(failure)throw failure;
        }
    });
}