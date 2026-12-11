"use strict";

function bindZtfM20Capture(scope,plan,artifactIO,alive){
    const same=(left,right)=>left && right && left.objectId===right.objectId &&
        left.sha256===right.sha256 && left.byteLength===right.byteLength;
    const pin=value=>value && /^ntfs:[a-f0-9]{16}:[a-f0-9]{32}$/.test(value.objectId) &&
        /^[a-f0-9]{64}$/.test(value.sha256) && Number.isSafeInteger(value.byteLength) && value.byteLength>0;
    const invocation=plan.fields.M20.invocation;
    const after=plan.fields.M20.spfc.outputXisf.replace(/-calibrated\.xisf$/,"-after.xisf");
    let used=false;
    function need(ok,reason){
        if(!ok)throw Error(reason);
    }
    return function collectM20(proposed,arg,consent){
        need(!used && Object.keys(scope).every(key=>proposed[key]===scope[key]) &&
            consent && consent.invocation===invocation && /^[a-f0-9]{64}$/.test(consent.startSha256) &&
            alive(scope,consent)===true,"ZTF_M20_CAPTURE_AUTHORITY");
        used=true;
        const {baseline,attempt}=arg;
        need(attempt.field==="M20" && attempt.invocation===invocation &&
            Object.keys(scope).every(key=>attempt[key]===scope[key]) &&
            same(attempt.source,baseline) && attempt.attempted===true && typeof attempt.validModel==="boolean" &&
            attempt.treatmentPublished===false && Number.isSafeInteger(attempt.startOrdinal) &&
            Number.isSafeInteger(attempt.endOrdinal) && 0<attempt.startOrdinal &&
            attempt.endOrdinal>attempt.startOrdinal && pin(baseline) && pin(attempt.after) && pin(attempt.console) &&
            new Set([baseline.objectId,attempt.after.objectId,attempt.console.objectId]).size===3,
            "ZTF_M20_CAPTURE_MARS_PROOF");
        const observed=artifactIO.readPin(after,80*1024*1024);
        need(observed.sha256===attempt.after.sha256 && observed.byteLength===attempt.after.byteLength &&
            alive(scope,consent)===true,"ZTF_M20_CAPTURE_AFTER_PIN");
        const claim=Object.freeze({attempted:true,modelValid:attempt.validModel,unexpectedModelFile:false,
            treatmentPublished:false,startOrdinal:attempt.startOrdinal,endOrdinal:attempt.endOrdinal,
            artifacts:Object.freeze({before:baseline,after:attempt.after,console:attempt.console})});
        return Object.freeze({claim,console:attempt.console,after:attempt.after});
    };
}