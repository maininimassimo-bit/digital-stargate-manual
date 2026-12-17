"use strict";

const {openAuthority}=require("./autorita.cjs");

function openPermitIssuer(options){
    if(typeof options?.signInsideVault!=="function")throw Error("MARS_ISSUER_VAULT_REQUIRED");
    const authority=openAuthority(options);
    function issue(request){
        if(!request || !["START_NATIVE","CLOSE_NATURAL"].includes(request.action))
            throw Error("MARS_ISSUER_ACTION");
        const starting=request.action==="START_NATIVE";
        const issued=starting?authority.issueStart(request):authority.issueClose(request);
        const consumed=starting?authority.consumeStart(issued.proof,request):authority.consumeClose(issued.proof,request);
        if(consumed!==true)throw Error("MARS_ISSUER_CONSUMPTION");
        return issued.packet;
    }
    return Object.freeze({joinClaim:authority.joinClaim,issue,issuePlan:authority.issuePlan});
}
module.exports={openPermitIssuer};
