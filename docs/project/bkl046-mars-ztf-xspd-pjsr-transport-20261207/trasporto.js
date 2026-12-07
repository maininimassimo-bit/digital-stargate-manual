"use strict";

function bindZtfXspdSupervisor(endpoint, openLocalPipe, isAdmitted) {
    if (typeof openLocalPipe!=="function" || typeof isAdmitted!=="function" || isAdmitted()!==true)
        throw Error("ZTF_XSPD_TRANSPORT_ADMISSION");
    const channel=openLocalPipe(endpoint);
    let closing=false, pending=false;
    function exchange(name,payload) {
        if (closing || pending || isAdmitted()!==true)
            throw Error("ZTF_XSPD_TRANSPORT_ADMISSION");
        const message=JSON.stringify({name,...payload});
        pending=true;
        channel.send(message);
        const reply=JSON.parse(channel.receiveAcceptance());
        if (!reply || typeof reply!=="object" || Object.keys(reply).length!==1 || isAdmitted()!==true)
            throw Error("ZTF_XSPD_TRANSPORT_RESPONSE");
        if (typeof reply.error==="string")
            throw Error(reply.error);
        if (!Object.prototype.hasOwnProperty.call(reply,"result"))
            throw Error("ZTF_XSPD_TRANSPORT_RESPONSE");
        pending=false;
        return reply.result;
    }
    const supervisor=Object.freeze({
        live(){return !closing && isAdmitted()===true;},
        authorizeBaseline(scope,before,input){return exchange("before",{scope,before,input});},
        approveProfile(scope,before,after,input){return exchange("merged",{scope,before,after,input});},
        holdExport(binding,proposed){return exchange("export",{binding,proposed});}
    });
    function close(){
        if (!closing) {
            closing=true;
            channel.close();
        }
    }
    return Object.freeze({supervisor,close});
}

if(typeof module!=="undefined") module.exports={bindZtfXspdSupervisor};
