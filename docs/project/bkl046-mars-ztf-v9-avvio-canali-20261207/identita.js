"use strict";

function bindZtfIdentityExport(scope,plan,options){
    const {root,pins,library,readFilePin,assertLive}=options;
    const {operation,request,reservation,session}=scope;
    const fields=["Orion","M20"];
    const same=(left,right)=>left && right && left.objectId===right.objectId &&
        left.sha256===right.sha256 && left.byteLength===right.byteLength;
    function need(ok,reason){
        if(!ok)throw Error(reason);
    }
    const used=new Set();
    need(root.startsWith("O:/") && root.endsWith("/"+reservation) &&
        pins.Orion.endpoint!==pins.M20.endpoint && [pins.Orion.endpoint,pins.M20.endpoint].every(
            endpoint=>!options.otherEndpoints.includes(endpoint)),"ZTF_IDENTITY_HOST_CONFIG");
    return function attestIdentityExport(proposed,arg){
        const field=arg.field;
        need(fields.includes(field) && !used.has(field) &&
            Object.keys(scope).every(key=>proposed[key]===scope[key]) &&
            assertLive(scope,field)===true,"ZTF_IDENTITY_HOST_AUTHORITY");
        used.add(field);
        const slot=Object.freeze({operation,request,reservation,session,field,invocation:plan.fields[field].invocation});
        const prefix=root+"/stage-"+(field==="Orion"?"1":"2")+"-";
        const source=prefix+"calibrated.xisf",output=prefix+"identity.xisf";
        need(plan.fields[field].spfc.outputXisf===source && !File.exists(output),"ZTF_IDENTITY_HOST_PATH");
        const transport=bindScientificSupervisorTransport(pins[field],plan.nonce,field,library,
            candidate=>candidate===slot && assertLive(scope,field)===true,"IDENTITY");
        try {
            need(transport.request("reserve",slot,{baseline:arg.pin,path:output})===true,"ZTF_IDENTITY_HOST_RESERVE");
            const before=new Set(Array.from(ImageWindow.windows,item=>item.mainView.id));
            const name="BKL046_"+reservation.replace(/-/g,"")+"_"+field+"_identity";
            const windows=ImageWindow.open(source,name,"no-normalize non-interactive verbosity 0",true);
            need(Array.isArray(windows),"ZTF_IDENTITY_HOST_VIEW");
            const created=windows.filter(item=>item && !item.isNull && item.mainView && !before.has(item.mainView.id));
            let originalFailure;
            try {
                need(windows.length===1 && created.length===1 && created[0].mainView.id===name,
                    "ZTF_IDENTITY_HOST_VIEW");
                need(assertLive(scope,field)===true && !File.exists(output),"ZTF_IDENTITY_HOST_PATH");
                need(created[0].saveAs(output,false,false,true,true,"non-interactive")===true,"ZTF_IDENTITY_HOST_SAVE");
            }catch(error){
                originalFailure=error;
            }finally{
                for(const view of new Set(created)){
                    try{ if(!view.isNull)view.forceClose(); }catch(error){ if(!originalFailure)originalFailure=error; }
                }
            }
            if(originalFailure)throw originalFailure;
            need(assertLive(scope,field)===true,"ZTF_IDENTITY_HOST_AUTHORITY");
            const file=readFilePin(output,80*1024*1024);
            const proof=transport.request("readback",slot,{file});
            need(proof && proof.field===field && proof.stage==="POST_SPFC_BEFORE_MGC" &&
                same(proof.source,arg.pin) && proof.artifact.objectId!==arg.pin.objectId &&
                proof.artifact.sha256===file.sha256 && proof.artifact.byteLength===file.byteLength &&
                proof.matchesEncoding===true && proof.pixelCount===9461760 && proof.verifiedProperties===7 &&
                proof.wcsSamples===1089 && Number.isFinite(proof.maxArcsec) && proof.maxArcsec>=0 &&
                proof.maxArcsec<=plan.fields[field].spfc.orientationPolicy.maxArcsec,
                "ZTF_IDENTITY_HOST_PROOF");
            return Object.freeze({...scope,...proof});
        }catch(error){
            try{transport.close();}catch(_){}
            throw error;
        }
    };
}