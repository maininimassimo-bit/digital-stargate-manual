"use strict";

function bindZtfOrionHost(library, parent, config, io) {
    const {scope,root,nonce,invocation,coveredPixels,pin}=config;
    const {operation,request,reservation,session}=scope;
    const fieldScope=Object.freeze({operation,request,reservation,session,field:"Orion",invocation});
    const sameScope=(left,right)=>left && Object.keys(right).every(key=>left[key]===right[key]);
    const samePin=(left,right)=>left && right && left.objectId===right.objectId &&
        left.sha256===right.sha256 && left.byteLength===right.byteLength;
    const validPin=value=>value && typeof value.objectId==="string" && value.objectId.length>0 &&
        /^[a-f0-9]{64}$/.test(value.sha256) && Number.isSafeInteger(value.byteLength) && value.byteLength>0;
    function requireOrion(condition,reason){
        if(!condition)throw Error(reason);
    }
    requireOrion(typeof root==="string" && root.startsWith("O:/") && root.endsWith("/"+scope.reservation) &&
        /^[\x21-\x7e]{1,128}$/.test(invocation) && Number.isSafeInteger(coveredPixels) &&
        coveredPixels>0 && coveredPixels<=9461760,"ZTF_ORION_HOST_CONFIG");
    const paths=Object.freeze({root,coveredPixels,baseline:root+"/stage-1-calibrated.xisf",
        model:root+"/stage-1-model.xisf",output:root+"/stage-1-treated.xisf"});
    let pending=null, certified=null, attested=false;

    function orionWorkingCopy(proposed,arg){
        requireOrion(pending===null && sameScope(proposed,scope) && arg && arg.field==="Orion" &&
            validPin(arg.baseline) && validPin(arg.model) && arg.baseline.objectId!==arg.model.objectId &&
            parent.assertCurrentAdmission(scope)===true,"ZTF_ORION_HOST_PREPARE");
        const objects=Object.freeze({baseline:Object.freeze({...arg.baseline}),model:Object.freeze({...arg.model})});
        pending=Object.freeze({objects,hooks:Object.freeze({})});
        return pending;
    }

    function applyOrion(proposed,objects,hooks){
        requireOrion(pending && certified===null && pending.objects===objects && pending.hooks===hooks &&
            sameScope(proposed,{...scope,field:"Orion"}) &&
            parent.assertCurrentAdmission(scope)===true,"ZTF_ORION_HOST_APPLY");
        certified={};
        const transport=bindScientificSupervisorTransport(pin,nonce,"Orion",io,
            candidate=>sameScope(candidate,fieldScope) && parent.assertCurrentAdmission(scope)===true,"ORION");
        let proof;
        try {
            proof=applyNativeOrionWorkingCopy(fieldScope,paths,objects.baseline,objects.model,transport,io.readFilePin);
        } catch(error) {
            try{transport.close();}catch(_){}
            throw error;
        }
        transport.close();
        requireOrion(proof.field==="Orion" && samePin(proof.source,objects.baseline) &&
            samePin(proof.model,objects.model) && validPin(proof.artifact) &&
            proof.artifact.objectId!==objects.baseline.objectId && proof.artifact.objectId!==objects.model.objectId &&
            proof.pixels===9461760 && proof.covered===coveredPixels,"ZTF_ORION_HOST_PROOF");
        certified=Object.freeze({...proof,source:objects.baseline,model:objects.model,
            artifact:Object.freeze({...proof.artifact})});
        return certified;
    }

    function attestTreatment(proposed,arg,product){
        requireOrion(certified && product===certified && !attested && sameScope(proposed,scope) &&
            arg && arg.field==="Orion" && samePin(arg.baseline,certified.source) &&
            samePin(arg.model,certified.model) && parent.assertCurrentAdmission(scope)===true,
            "ZTF_ORION_HOST_ATTEST");
        attested=true;
        return Object.freeze({...scope,field:"Orion",source:product.source,artifact:product.artifact});
    }

    return Object.freeze({
        library:Object.freeze({...library,applyOrion}),
        parent:Object.create(parent,{orionWorkingCopy:{value:orionWorkingCopy},attestTreatment:{value:attestTreatment}})
    });
}