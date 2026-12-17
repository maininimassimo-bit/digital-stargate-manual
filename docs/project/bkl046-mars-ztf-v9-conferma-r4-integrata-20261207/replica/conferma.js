"use strict";

function bindHandoffConfirmation(pin, library) {
    const hash=/^[a-f0-9]{64}$/;
    const prefix="\\\\.\\pipe\\BKL046-MARS-PIPE-";
    function bytes(value) {
        return ByteArray.stringToUTF8(value);
    }
    function sha(value) {
        return new CryptographicHash(CryptographicHash.SHA256).hash(bytes(value)).toHex();
    }
    function wire(value) {
        if(value===null || typeof value!=="object") return JSON.stringify(value).replace(/[\x7f-\uffff]/g,
            char=>"\\u"+char.charCodeAt(0).toString(16).padStart(4,"0"));
        return "{"+Object.keys(value).sort().map(key=>JSON.stringify(key)+":"+wire(value[key])).join(",")+"}";
    }
    if(!pin || typeof pin.endpoint!=="string" || !hash.test(pin.receiptSha256))
        throw Error("ZTF_HANDOFF_CONFIRMATION_PIN");
    const {endpoint,receiptSha256}=pin;
    let used=false;
    return function assertAuthorizedHandoff(scope, proof) {
        if(used) throw Error("ZTF_HANDOFF_CONFIRMATION_REPLAY");
        used=true;
        if(!/^[a-f0-9]{32}$/.test(proof.nonce) ||
           endpoint!==prefix+sha("BKL046-ZTF-HANDOFF:"+proof.nonce).slice(0,32))
            throw Error("ZTF_HANDOFF_CONFIRMATION_PIPE");
        const request=wire({schema:"BKL046_ZTF_HANDOFF_REQUEST_V1",scope,proof});
        const channel=library.openLocalPipe(endpoint);
        try {
            channel.send(request);
            const raw=channel.receiveAcceptance();
            if(sha(raw)!==receiptSha256) throw Error("ZTF_HANDOFF_CONFIRMATION_RECEIPT_PIN");
            const receipt=JSON.parse(raw);
            if(wire(receipt)!==raw || Object.keys(receipt).sort().join()!=="requestSha256,schema,token" ||
               receipt.schema!=="BKL046_ZTF_HANDOFF_ACCEPTED_V1" || receipt.requestSha256!==sha(request) ||
               typeof receipt.token!=="string" || !hash.test(receipt.token))
                throw Error("ZTF_HANDOFF_CONFIRMATION_RECEIPT_SCOPE");
            return true;
        } finally {
            channel.close();
        }
    };
}
