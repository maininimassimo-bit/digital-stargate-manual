"use strict";

function bindPhotometryPipeBroker(plan,tableScope,runScope,transport,checkLive,openRaw,stagingRoot) {
    const need=(ok,code)=>{if(!ok) throw Error(code);};
    const roles=["science","mask"];
    const same=scope=>["operation","reservation","request","tableSha256"]
        .every(key=>scope?.[key]===tableScope[key]);
    const root=stagingRoot.replace(/\\+$/,"");
    need(/^[A-Za-z]:\\[^\r\n]+$/.test(root) && typeof openRaw==="function" &&
        typeof checkLive==="function","PHOTO_BROKER_CONFIG");
    const claimed=new Map(), released=new Set();
    let exchange=null, pins=null;
    const isLive=scope=>same(scope) && checkLive(runScope)===true;
    const control=()=>({field:plan.field,visit:plan.visit,exchange});
    function verify(reply,status){
        need(reply && reply.status===status && reply.exchange===exchange,"PHOTO_BROKER_REPLY");
    }
    function holdFits(scope,field,visit,role,pin){
        need(isLive(scope) && field===plan.field && visit===plan.visit && roles.includes(role) &&
             !claimed.has(role) && released.size===0 && pin===plan.images[role].sha256,"PHOTO_HOLD_SCOPE");
        if(exchange===null){
            const expected=Object.fromEntries(roles.map(key=>[key,plan.images[key].sha256]));
            const held=transport.request("hold",runScope,{field,visit,pins:expected});
            need(held && held.status==="held" && /^[0-9a-f]{32}$/.test(held.exchange) &&
                held.files && Object.keys(held.files).length===2,"PHOTO_HOLD_REPLY");
            exchange=held.exchange;
            for(const key of roles){
                const item=held.files[key];
                need(item && item.fitsSha256===expected[key] && typeof item.path==="string" &&
                     item.path.startsWith(root+"\\") &&
                     /^held-[0-9a-f]{32}\.fits$/.test(item.path.slice(root.length+1)),
                     "PHOTO_HOLD_PATH");
            }
            need(held.files.science.path!==held.files.mask.path,"PHOTO_HOLD_PATH_ALIAS");
            pins=held.files;
        }
        const item=pins[role];
        const state={path:item.path,windows:null};
        claimed.set(role,state);
        return {
            path:item.path,sha256:item.fitsSha256,
            valid(current,window){
                return isLive(current) && !released.has(role) &&
                    (window===null || state.windows?.length===1 && state.windows[0]===window);
            },
            close(){
                if(released.has(role)) return false;
                released.add(role);
                if(released.size===roles.length) verify(transport.request("release",runScope,control()),"released");
                return true;
            },
        };
    }
    return {
        isLive,holdFits,
        openFits(file){
            const state=[...claimed.values()].find(item=>item.path===file);
            need(state && state.windows===null && isLive(tableScope),"PHOTO_OPEN_SCOPE");
            verify(transport.request("validate",runScope,control()),"valid");
            const views=openRaw(file);
            state.windows=views;
            return views;
        },
        visitReleased(){return released.size===roles.length;},
    };
}
if(typeof module!=="undefined") module.exports=bindPhotometryPipeBroker;
