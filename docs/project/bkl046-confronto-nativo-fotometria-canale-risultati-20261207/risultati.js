"use strict";

function photometryReadbackBytes(scope,packet,hashText) {
    const r=packet.receipt;
    if(r.reservation!==scope.reservation || r.request!==scope.request ||
       !/^[a-f0-9]{64}$/.test(r.resultSha256)) throw Error("PHOTO_RESULT_SCOPE");
    const payload=JSON.stringify(["BKL046_PHOTOMETRY_READBACK_V1",scope.operation,r.reservation,r.request,
        r.field,r.visit,r.tableSha256,packet.records]);
    if(!/^[\x20-\x7e]+$/.test(payload) || payload.length>32768 ||
        hashText(payload)!==r.resultSha256) throw Error("PHOTO_RESULT_PIN");
    return payload;
}

function submitPhotometryReadback(transport,scope,packet,hashText) {
    const payload=photometryReadbackBytes(scope,packet,hashText);
    const receipt=packet.receipt;
    const visit={field:receipt.field,visit:receipt.visit};
    function confirmed(reply,status) {
        if(!reply || reply.status!==status || reply.field!==visit.field || reply.visit!==visit.visit)
            throw Error("PHOTO_RESULT_REPLY");
    }
    confirmed(transport.request("result-start",scope,{...visit,receipt,size:payload.length}),"receiving");
    for(let offset=0;offset<payload.length;offset+=4096){
        const reply=transport.request("result-chunk",scope,{...visit,offset,text:payload.slice(offset,offset+4096)});
        confirmed(reply,"chunk");
        if(reply.offset!==Math.min(offset+4096,payload.length)) throw Error("PHOTO_RESULT_OFFSET");
    }
    const reply=transport.request("result-end",scope,visit);
    confirmed(reply,"accepted");
    if(reply.sha256!==receipt.resultSha256) throw Error("PHOTO_RESULT_READBACK");
    return reply;
}

if(typeof module!=="undefined") module.exports={photometryReadbackBytes,submitPhotometryReadback};
