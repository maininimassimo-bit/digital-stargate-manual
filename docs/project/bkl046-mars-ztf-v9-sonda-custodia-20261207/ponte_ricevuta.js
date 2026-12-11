"use strict";

function publishOrientationReceipt(endpoint, evidence, transport, guard) {
    const schema="BKL046_ZTF_ORIENTATION_RECEIPT_CHANNEL_V1";
    const hex=/^[a-f0-9]{64}$/;
    const hash=raw=>new CryptographicHash(CryptographicHash.SHA256)
        .hash(ByteArray.stringToUTF8(raw)).toHex();
    requireOrientation(guard()===true,"ZTF_ORIENTATION_BRIDGE_ADMISSION");
    const pipe=transport(endpoint);
    let seq=0;
    function exchange(kind,body,closing) {
        requireOrientation(guard()===true,"ZTF_ORIENTATION_BRIDGE_ADMISSION");
        const raw=JSON.stringify({schema,seq:++seq,kind,...body});
        pipe.send(raw);
        const reply=JSON.parse(pipe.receiveAcceptance());
        requireOrientation(reply.schema===schema && reply.seq===seq && reply.requestSha256===hash(raw) &&
            (closing ? hex.test(reply.receiptSha256) : !("receiptSha256" in reply)),
            "ZTF_ORIENTATION_BRIDGE_RECEIPT");
        requireOrientation(guard()===true,"ZTF_ORIENTATION_BRIDGE_ADMISSION");
    }
    try {
        for (const field of ORIENT_FIELDS) {
            const row=evidence.fields[field];
            for (const mode of ORIENT_MODES)
                exchange("samples",{field,mode,width:row.width,height:row.height,
                    input:row.input,samples:row.modes[mode]},false);
        }
        exchange("complete",{scope:evidence.scope,pid:evidence.pid},true);
        return true;
    } finally {pipe.close();}
}

function executeReviewedOrientation(config) {
    const library={openLocalPipe:openBkl046NativePipe};
    const live=bindZtfLiveAdmission(config.nonce,config.liveAdmission,config.scope,library,ORIENT_OP);
    const profile=bindZtfNativeProfile(CoreApplication,config.nativeProfile,live.assertProfileCustody);
    const admitted=()=>live.assertCurrentAdmission(config.scope);
    const isolated=()=>profile(config.nativeProfile.slot,config.scope.reservation);
    const guard=()=>admitted()===true && isolated()===true;
    // The supervisor rereads the retained input identities while answering the live channel.
    const expectedPaths=new Set(ORIENT_FIELDS.map(field=>config.plan.fields[field].path));
    try {
        return runNativeOrientationProbe(config.scope,config.plan,{
            assertCurrentAdmission:admitted,
            assertProfileCustody:isolated,
            assertInputHeld:path=>expectedPaths.has(path) && admitted(),
            originalPid:()=>Number(CoreApplication.pid),
            publishObservation:evidence=>publishOrientationReceipt(config.receiptEndpoint,evidence,
                openBkl046NativePipe,guard)
        });
    } finally{live.close();}
}
