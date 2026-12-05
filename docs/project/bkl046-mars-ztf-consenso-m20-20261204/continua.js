"use strict";

function canon(value) {
    return JSON.stringify(Object.fromEntries(Object.keys(value).sort().map(key=>[key,value[key]])));
}

function bindZtfM20Continuation(orionBinding, m20Invocation, orionProofSha256, treatmentSha256, hashAscii) {
    const scope = Object.freeze({...orionBinding, field:"M20", invocation:m20Invocation, sequence:2,
        orionProofSha256, treatmentSha256});
    let started=false, grantHash=null, consumed=false;
    const grant = canon({...scope,schema:"BKL046_ZTF_M20_CONTINUATION_GRANT_V1"});
    return {
        receiveGrant(raw) {
            if (started) throw new Error("ZTF_M20_GRANT_REPLAY");
            started=true;
            if (raw !== grant) throw new Error("ZTF_M20_GRANT_DIFFERS");
            grantHash=hashAscii(raw);
            return canon({...scope,grantSha256:grantHash,schema:"BKL046_ZTF_M20_CONTINUATION_READ_V1"});
        },
        receiveStart(raw) {
            if (consumed || grantHash===null) throw new Error("ZTF_M20_START_ORDER");
            consumed=true;
            if (raw !== canon({...scope,grantSha256:grantHash,schema:"BKL046_ZTF_M20_CONTINUATION_START_V1"}))
                throw new Error("ZTF_M20_START_DIFFERS");
            return true;
        }
    };
}

if (typeof module !== "undefined" && module.exports)
    module.exports={bindZtfM20Continuation};