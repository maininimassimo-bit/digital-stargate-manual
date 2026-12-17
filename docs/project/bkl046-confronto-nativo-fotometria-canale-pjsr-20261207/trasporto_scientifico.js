"use strict";

function bindScientificSupervisorTransport(pin,nonce,field,library,assertLive,protocol) {
    const hash=/^[a-f0-9]{64}$/;
    const prefix="\\\\.\\pipe\\BKL046-MARS-PIPE-";
    const sha=text=>new CryptographicHash(CryptographicHash.SHA256)
        .hash(ByteArray.stringToUTF8(text)).toHex();
    if(!["SPFC","MARS","ORION","IDENTITY","PHOTOMETRY"].includes(protocol) || !pin || !/^[0-9a-f]{32}$/.test(nonce) || !["Orion","M20"].includes(field) ||
       pin.endpoint!==prefix+sha("BKL046-ZTF-"+protocol+":"+field+":"+nonce).slice(0,32) ||
       !hash.test(pin.tokenSha256) || typeof assertLive!=="function")
        throw Error(("ZTF_"+protocol+"_TRANSPORT_CONFIG"));
    const {endpoint,tokenSha256}=pin;
    let connection=null,seq=0,finished=false;
    function close(){
        if(connection!==null){
            const active=connection;
            connection=null;
            active.close();
        }
    }
    return {
        assertLive,
        request(action,scope,detail){
            if(finished || assertLive(scope)!==true) throw Error(("ZTF_"+protocol+"_TRANSPORT_ADMISSION"));
            try {
                const payload=JSON.stringify({action,scope,detail}).replace(/[\x7f-\uffff]/g,
                    char=>"\\u"+char.charCodeAt(0).toString(16).padStart(4,"0"));
                if(!/^[\x20-\x7e]{1,16384}$/.test(payload)) throw Error(("ZTF_"+protocol+"_TRANSPORT_LENGTH"));
                if(connection===null)connection=library.openLocalPipe(endpoint);
                const digest=sha(payload);
                connection.send(JSON.stringify({byteLength:payload.length,schema:("BKL046_ZTF_"+protocol+"_REQUEST_V1"),
                    seq:++seq,sha256:digest}));
                for(let offset=0;offset<payload.length;offset+=1024)connection.send(payload.slice(offset,offset+1024));
                const reply=JSON.parse(connection.receiveAcceptance());
                if(reply.schema!==("BKL046_ZTF_"+protocol+"_REPLY_V1") || reply.seq!==seq ||
                   !hash.test(reply.token) || sha(reply.token)!==tokenSha256 || reply.requestSha256!==digest ||
                   assertLive(scope)!==true)
                    throw Error(("ZTF_"+protocol+"_TRANSPORT_REPLY"));
                if(action==="readback" || protocol==="PHOTOMETRY" && action==="finish"){
                    finished=true;
                    close();
                }
                return reply.result;
            } catch(error) {
                finished=true;
                try{close();}catch(_){}
                throw error;
            }
        },
        close(){finished=true;close();},
    };
}
