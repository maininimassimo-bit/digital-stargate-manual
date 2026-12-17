"use strict";

function bindZtfConfiguredHost(root,library,rawParent,config){
    const forwarded=["hashAscii","gaiaClass","attestGaia","spfcHooks","attestSpfc","modelDescriptor",
        "assertModelReference","mgcHooks","attestModelAttempt","attestIdentityExport",
        "orionWorkingCopy","attestTreatment","collectM20"];
    let plan=null, science=null, orion=null, identity=null, allowedM20=null, covered=null;
    let io=null, terminalCapture=null, m20Attempt=null;
    const pins=config.channels;
    const otherEndpoints=[config.confirmation.endpoint,config.liveAdmission.endpoint];
    function need(ok,reason){
        if(!ok)throw Error(reason);
    }
    function sameScope(wanted){
        return wanted && plan && Object.keys(plan.scope).every(key=>wanted[key]===plan.scope[key]);
    }
    function allowed(scope,field){
        return sameScope(scope) && rawParent.assertCurrentAdmission(scope)===true &&
            (field!=="M20" || allowedM20!==null &&
             rawParent.assertM20Continuation(scope,allowedM20)===true);
    }
    function configure(scope,proposed){
        if(plan!==null)return plan===proposed && sameScope(scope);
        if(rawParent.assertPinnedInputs(scope,proposed)!==true)return false;
        need(proposed.endpoint===pins.terminal && proposed.xspdEndpoint===pins.xspd && proposed.nonce===config.nonce,
            "ZTF_CONFIGURED_PLAN_CHANNELS");
        const external=[...otherEndpoints,pins.orion.endpoint,...Object.values(pins.identity).map(pin=>pin.endpoint)];
        const all=[proposed.endpoint,proposed.xspdEndpoint,...external,pins.gaia.endpoint,
            ...Object.values(pins.spfc).map(pin=>pin.endpoint),...Object.values(pins.mars).map(pin=>pin.endpoint)];
        plan=proposed;
        io=bindZtfReadOnlyArtifacts(root,scope,current=>allowed(current,null));
        terminalCapture=bindZtfM20Capture(scope,plan,io,(current,consent)=>
            allowedM20!==null && consent.startSha256===allowedM20.startSha256 && allowed(current,"M20"));
        science=bindZtfScientificHooks(rawParent,library,plan,{root,gaiaPin:pins.gaia,spfcPins:pins.spfc,
            marsPins:pins.mars,otherEndpoints:external,artifactIO:io,
            m20Allowed:(current,invocation)=>invocation===plan.fields.M20.invocation && allowed(current,"M20")});
        identity=bindZtfIdentityExport(scope,plan,{root,pins:pins.identity,library,
            otherEndpoints:all.filter(endpoint=>!Object.values(pins.identity).some(pin=>pin.endpoint===endpoint)),
            assertLive:allowed,readFilePin:io.readPin});
        return true;
    }
    const parent=Object.create(rawParent,{
        assertPinnedInputs:{value:configure},
        assertM20Continuation:{value:function(scope,consent){
            const accepted=sameScope(scope) && consent && consent.invocation===plan.fields.M20.invocation &&
                /^[a-f0-9]{64}$/.test(consent.startSha256) && rawParent.assertM20Continuation(scope,consent)===true;
            if(accepted && allowedM20===null)allowedM20=Object.freeze({...consent});
            return !!accepted && allowedM20.startSha256===consent.startSha256;
        }},
        ...Object.fromEntries(forwarded.map(name=>[name,{value:function(...args){
            need(science!==null,"ZTF_CONFIGURED_HOST_NOT_READY");
            if(name==="attestIdentityExport")return identity(...args);
            if(name==="attestModelAttempt"){
                const result=science.parent.attestModelAttempt(...args);
                if(result.field==="M20")m20Attempt=result;
                return result;
            }
            if(name==="collectM20"){
                need(m20Attempt!==null && args[1].attempt===m20Attempt,"ZTF_CONFIGURED_M20_ATTEMPT");
                return terminalCapture(...args);
            }
            if(name==="attestSpfc"){
                const result=science.parent.attestSpfc(...args);
                if(result.field==="Orion")covered=args[2].dnProof.covered;
                return result;
            }
            if(name==="orionWorkingCopy"){
                need(orion===null && Number.isSafeInteger(covered),"ZTF_CONFIGURED_ORION_READBACK");
                orion=bindZtfOrionHost(library,rawParent,{scope:plan.scope,root,nonce:plan.nonce,
                    invocation:plan.fields.Orion.invocation,coveredPixels:covered,pin:pins.orion},
                    {openLocalPipe:library.openLocalPipe,readFilePin:io.readPin});
                return orion.parent.orionWorkingCopy(...args);
            }
            if(name==="attestTreatment"){
                need(orion!==null,"ZTF_CONFIGURED_ORION_READBACK");
                return orion.parent.attestTreatment(...args);
            }
            return science.parent[name](...args);
        }}]))
    });
    return Object.freeze({
        parent,
        library:Object.freeze({...library,applyOrion(...args){
            need(orion!==null,"ZTF_CONFIGURED_ORION_READBACK");
            return orion.library.applyOrion(...args);
        }}),
        close(){if(science!==null)science.close();}
    });
}