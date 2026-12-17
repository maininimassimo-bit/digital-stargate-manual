"use strict";

function bindZtfReadOnlyArtifacts(root,scope,assertLive){
    if(typeof root!=="string" || !root.startsWith("O:/") ||
       !root.endsWith("/"+scope.reservation) || typeof assertLive!=="function")
        throw Error("ZTF_NATIVE_ARTIFACT_ROOT");
    function need(ok,reason){
        if(!ok)throw Error(reason);
    }
    const leaves=/^stage-(?:1-(?:model|identity|treated)|2-(?:model|identity|after))\.xisf$/;
    return Object.freeze({
        readPin(path,cap){
            need(typeof path==="string" && path.startsWith(root+"/") &&
                leaves.test(path.slice(root.length+1)) &&
                Number.isSafeInteger(cap) && cap>0 && cap<=80*1024*1024,
                "ZTF_NATIVE_ARTIFACT_PATH");
            need(assertLive(scope)===true,"ZTF_NATIVE_ARTIFACT_ADMISSION");
            const file=new File;
            try {
                file.openForReading(path);
                const size=file.size;
                need(Number.isSafeInteger(size) && size>0 && size<=cap,"ZTF_NATIVE_ARTIFACT_SIZE");
                const raw=file.read(DataType_ByteArray,size);
                need(raw && raw.length===size && file.size===size,"ZTF_NATIVE_ARTIFACT_READ");
                need(assertLive(scope)===true,"ZTF_NATIVE_ARTIFACT_ADMISSION");
                const hash=new CryptographicHash(CryptographicHash.SHA256).hash(raw).toHex();
                need(/^[a-f0-9]{64}$/.test(hash) && assertLive(scope)===true,"ZTF_NATIVE_ARTIFACT_PIN");
                return Object.freeze({sha256:hash,byteLength:size});
            }finally{
                if(file.isOpen)file.close();
            }
        }
    });
}