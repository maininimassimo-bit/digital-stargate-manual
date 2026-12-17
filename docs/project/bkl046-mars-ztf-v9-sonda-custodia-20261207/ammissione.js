"use strict";

function bindZtfLiveAdmission(nonce,pin,scope,library,operation="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC") {
    const schema="BKL046_ZTF_LIVE_R4_V1";
    const sha=text=>new CryptographicHash(CryptographicHash.SHA256)
        .hash(ByteArray.stringToUTF8(text)).toHex();
    const prefix="\\\\.\\pipe\\BKL046-MARS-PIPE-";
    const hex=/^[a-f0-9]{64}$/;
    const keys=["operation","request","reservation","session","subjectSha256"];
    function need(ok,reason){
        if(!ok)throw Error(reason);
    }
    need(pin && /^[a-f0-9]{32}$/.test(nonce) && hex.test(pin.tokenSha256) &&
        pin.endpoint===prefix+sha("BKL046-ZTF-LIVE-R4:"+nonce).slice(0,32),
        "ZTF_LIVE_R4_PIN");
    const scoped=Object.freeze(Object.fromEntries(keys.map(key=>[key,scope[key]])));
    need(["BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC","BKL046_MARS_ZTF_ORIENTATION_ONLY"].includes(operation) &&
        scoped.operation===operation &&
        /^[\x21-\x7e]{1,128}$/.test(scoped.request) &&
        /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(scoped.reservation) &&
        Number.isSafeInteger(scoped.session) && scoped.session>0 && hex.test(scoped.subjectSha256),
        "ZTF_LIVE_R4_SCOPE");
    const {endpoint,tokenSha256}=pin;
    let connection=null,seq=0,ended=false;
    function dispose(){
        ended=true;
        if(connection!==null){
            const owned=connection;
            connection=null;
            owned.close();
        }
    }
    function exchange(action,profile){
        need(!ended && seq<(action==="close"?8192:8191),"ZTF_LIVE_R4_ENDED");
        if(connection===null)connection=library.openLocalPipe(endpoint);
        const request=JSON.stringify(profile===undefined?{action,schema,scope:scoped,seq:++seq}:
            {action,profile,schema,scope:scoped,seq:++seq});
        connection.send(request);
        const raw=connection.receiveAcceptance();
        const reply=JSON.parse(raw);
        need(hex.test(reply.token) && sha(reply.token)===tokenSha256 &&
            raw===JSON.stringify({requestSha256:sha(request),schema,seq,token:reply.token}),
            "ZTF_LIVE_R4_REPLY");
    }
    return Object.freeze({
        assertCurrentAdmission(proposed){
            if(ended || !proposed || !keys.every(key=>proposed[key]===scoped[key]))return false;
            try{
                exchange("check");
                return true;
            }catch(_){
                try{dispose();}catch(_){}
                return false;
            }
        },
        assertProfileCustody(proposed){
            if(ended || !proposed || proposed.reservation!==scoped.reservation)return false;
            const {configDirectory,filters,pid,reservation,slot,whiteReferences}=proposed;
            try{
                exchange("profile",{configDirectory,filters,pid,reservation,slot,whiteReferences});
                return true;
            }catch(_){
                try{dispose();}catch(_){}
                return false;
            }
        },
        close(){
            try{
                if(!ended && connection!==null)exchange("close");
            }finally{
                dispose();
            }
        }
    });
}