"use strict";

function bindNativeSpfcHooks(scope,field,plan,supervisor) {
    if((field!=="Orion" && field!=="M20") || plan.field!==field ||
       !supervisor || typeof supervisor.request!=="function")
        throw Error("ZTF_NATIVE_SPFC_SCOPE");
    const sha=/^[a-f0-9]{64}$/;
    const context=Object.freeze({...scope,field,inputSha256:plan.inputFitsSha256});
    let stage="NEW", held=null;
    function requireSpfc(ok,reason) {
        if(!ok) throw Error(reason);
    }
    function ask(name,details) {
        requireSpfc(supervisor.assertLive(context)===true,"ZTF_NATIVE_SPFC_ADMISSION");
        return supervisor.request(name,context,details);
    }
    return {
        assertReferencePins(proposed){
            return proposed===plan && ask("reference",{input:plan.inputFits})===true;
        },
        assertAdmittedInput(proposed,input){
            requireSpfc(proposed===plan && input===plan.inputFits && ask("source",{input})===true,
                "ZTF_NATIVE_SPFC_SOURCE");
        },
        assertEffectiveSpectra(proposed,process){
            return proposed===plan && process.grayFilterName===plan.grayFilterName &&
                process.deviceQECurveName===plan.deviceQECurveName &&
                ask("spectra",{filter:plan.grayFilterName,qe:plan.deviceQECurveName})===true;
        },
        mark(name){
            const ordinal=ask("mark",{name});
            requireSpfc(Number.isSafeInteger(ordinal) && ordinal>0,"ZTF_NATIVE_SPFC_MARK");
            return ordinal;
        },
        assertFreshOutput(proposed,path){
            requireSpfc(stage==="NEW" && proposed===plan && path===plan.outputXisf &&
                ask("reserve",{path})===true,"ZTF_NATIVE_SPFC_RESERVE");
            stage="RESERVED";
        },
        holdSavedOutput(proposed,path){
            requireSpfc(stage==="RESERVED" && proposed===plan && path===plan.outputXisf,"ZTF_NATIVE_SPFC_HOLD");
            const pin=ask("hold",{path});
            requireSpfc(pin && sha.test(pin.sha256) && Number.isSafeInteger(pin.byteLength) && pin.byteLength>0,
                "ZTF_NATIVE_SPFC_HOLD");
            stage="HELD";
            held=Object.freeze({sha256:pin.sha256,byteLength:pin.byteLength,
                close(){if(stage==="HELD" || stage==="VERIFIED") stage="CLOSED";}});
            return held;
        },
        publishSpfcObservation(proposed,custody,observation){
            requireSpfc(stage==="HELD" && proposed===plan && custody===held,"ZTF_NATIVE_SPFC_READBACK");
            const row=ask("readback",{observation});
            requireSpfc(row && row.field===field && row.xisfSha256===held.sha256 &&
                row.verifiedProperties===7 && row.baseline && row.baseline.sha256===held.sha256 &&
                row.baseline.byteLength===held.byteLength,"ZTF_NATIVE_SPFC_READBACK");
            stage="VERIFIED";
            return row;
        },
    };
}
