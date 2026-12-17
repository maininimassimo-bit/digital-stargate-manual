"use strict";

function bindNativeGaiaHooks(scope,nonce,pin,library,assertAdmission) {
    const sha256=text=>new CryptographicHash(CryptographicHash.SHA256)
        .hash(ByteArray.stringToUTF8(text)).toHex();
    const prefix="\\\\.\\pipe\\BKL046-MARS-PIPE-";
    const hash=/^[a-f0-9]{64}$/;
    const expected=Object.freeze({...scope});
    if(!pin || !/^[a-f0-9]{32}$/.test(nonce) || !hash.test(pin.tokenSha256) ||
       pin.endpoint!==prefix+sha256("BKL046-ZTF-GAIA:"+nonce).slice(0,32) ||
       typeof assertAdmission!=="function")
        throw Error("ZTF_GAIA_CHANNEL_CONFIG");
    const {endpoint,tokenSha256}=pin;
    let used=false;
    function live(proposed) {
        if(!proposed || Object.keys(proposed).length!==Object.keys(expected).length ||
           !Object.keys(expected).every(key=>proposed[key]===expected[key]) ||
           assertAdmission(expected)!==true)
            throw Error("ZTF_GAIA_CHANNEL_AUTHORITY");
    }
    return {
        gaiaClass(){
            live(expected);
            if(typeof Gaia!=="function") throw Error("ZTF_GAIA_NATIVE_API");
            return Gaia;
        },
        attestGaia(proposed, observation, evidence){
            if(used) throw Error("ZTF_GAIA_CHANNEL_REPLAY");
            used=true;
            live(proposed);
            if(!observation || !Array.isArray(observation.cones) || observation.cones.length!==17 ||
               typeof evidence!=="string" || !/^[\x20-\x7e]{1,8192}$/.test(evidence))
                throw Error("ZTF_GAIA_CHANNEL_EVIDENCE");
            const pin=sha256(evidence);
            const pipe=library.openLocalPipe(endpoint);
            try {
                pipe.send(JSON.stringify({byteLength:evidence.length,schema:"BKL046_ZTF_GAIA_PUSH_V1",sha256:pin}));
                for(let offset=0;offset<evidence.length;offset+=1024){
                    live(proposed);
                    pipe.send(evidence.slice(offset,offset+1024));
                }
                const row=JSON.parse(pipe.receiveAcceptance());
                if(row.schema!=="BKL046_ZTF_GAIA_HELD_V1" || typeof row.token!=="string" ||
                   !hash.test(row.token) || sha256(row.token)!==tokenSha256 ||
                   row.catalogProfileVerified!==true || row.queryCones!==17 ||
                   !row.capture || row.capture.byteLength!==evidence.length || row.capture.sha256!==pin ||
                   !/^ntfs:[a-f0-9]{16}:[a-f0-9]{32}$/.test(row.capture.objectId))
                    throw Error("ZTF_GAIA_CHANNEL_RECEIPT");
                live(proposed);
                return {...expected,catalogProfileVerified:true,queryCones:17,capture:row.capture};
            } finally {
                pipe.close();
            }
        }
    };
}
