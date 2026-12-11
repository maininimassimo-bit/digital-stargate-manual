"use strict";

const XSPD_ORDER = Object.freeze([["Orion","before"],["Orion","after"],["M20","before"],["M20","after"]]);
const XSPD_SCOPE = ["operation","request","reservation","session","subjectSha256"];
const XSPD_HEX = /^[a-f0-9]{64}$/;
const XSPD_FAMILY = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC";

function xspdNeed(condition, reason) {
    if (!condition) throw new Error(reason);
}

function bindZtfSpectralExports(plan, {io, FilterManager, configure, supervisor, remainsIsolated}) {
    const scope = Object.freeze({...plan.scope});
    const descriptorSha256 = plan.launchDescriptorSha256;
    const nonce = plan.nonce;
    const invocations = Object.freeze({Orion:plan.fields.Orion.invocation,M20:plan.fields.M20.invocation});
    const working = Object.freeze({...plan.xspd});
    const directory = working.directory;
    xspdNeed(scope.operation===XSPD_FAMILY && Number.isSafeInteger(scope.session) && scope.session>0 &&
        typeof scope.request==="string" && /^[!-~]{1,128}$/.test(scope.request) &&
        /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(scope.reservation) &&
        XSPD_HEX.test(scope.subjectSha256) && XSPD_HEX.test(descriptorSha256) && /^[a-f0-9]{32}$/.test(nonce) &&
        invocations.Orion!==invocations.M20 &&
        Object.values(invocations).every(value=>typeof value==="string" && /^[!-~]{1,128}$/.test(value)) &&
        working.reservation===scope.reservation && /^O:\/(?:[^/\\:*?"<>|]+\/)+$/.test(directory) &&
        directory.split("/").slice(-2,-1)[0]===scope.reservation &&
        !directory.split("/").some(part=>part==="."||part==="..") && typeof configure==="function",
        "ZTF_PJSR_XSPD_EXPORT_SCOPE");

    let initialized = false, profile = null, ordinal = 0, pending = false;
    function live() {
        xspdNeed(remainsIsolated(working.slot,scope.reservation)===true && supervisor.live(scope)===true,
            "ZTF_PJSR_XSPD_EXPORT_ADMISSION");
    }
    function prepareSpectralProfile(proposed) {
        xspdNeed(!initialized && proposed && XSPD_SCOPE.every(key=>proposed[key]===scope[key]),
            "ZTF_PJSR_XSPD_EXPORT_PREPARE");
        initialized = true;
        live();
        profile = configure(working,io,FilterManager,()=>{live();return true;},
            (before,fragment)=>supervisor.authorizeBaseline(scope,before,fragment),
            (before,after,fragment)=>supervisor.approveProfile(scope,before,after,fragment));
        live();
        xspdNeed(profile && XSPD_HEX.test(profile.semanticCatalogSha256),"ZTF_PJSR_XSPD_EXPORT_PROFILE");
        profile = Object.freeze({...profile});
        return profile;
    }
    function readSpectralProfile(binding, prior) {
        xspdNeed(profile && prior && prior.semanticCatalogSha256===profile.semanticCatalogSha256 &&
            ordinal<XSPD_ORDER.length && !pending,"ZTF_PJSR_XSPD_EXPORT_ORDER");
        const [field,phase] = XSPD_ORDER[ordinal];
        const expected = Object.freeze({...scope,field,phase,invocation:invocations[field],descriptorSha256,nonce});
        xspdNeed(binding && Object.keys(expected).length===Object.keys(binding).length &&
            Object.keys(expected).every(key=>expected[key]===binding[key]),"ZTF_PJSR_XSPD_EXPORT_BINDING");
        pending = true;
        live();
        const stage = field==="Orion" ? 1 : 2;
        const path = directory+"stage-"+stage+"-"+phase+"-spfc.xspd";
        xspdNeed(!io.exists(path),"ZTF_PJSR_XSPD_EXPORT_COLLISION");
        const process = new FilterManager();
        process.task=FilterManager.Task_ExportXML;
        process.path=path;
        process.noGUIMessages=true;
        xspdNeed(process.task===FilterManager.Task_ExportXML && process.path===path &&
            process.noGUIMessages===true && process.executeGlobal()===true,"ZTF_PJSR_XSPD_EXPORT_FAILED");
        live();
        const size=io.size(path);
        xspdNeed(Number.isSafeInteger(size) && size>0 && size<=1024*1024,"ZTF_PJSR_XSPD_EXPORT_LENGTH");
        const data=io.read(path);
        xspdNeed(data && data.length===size && io.size(path)===size,"ZTF_PJSR_XSPD_EXPORT_CHANGED");
        const sha256=io.hashBytes(data);
        xspdNeed(XSPD_HEX.test(sha256),"ZTF_PJSR_XSPD_EXPORT_HASH");
        const receipt=supervisor.holdExport(expected,Object.freeze({path,byteLength:size,sha256}));
        live();
        xspdNeed(receipt && Object.keys(expected).every(key=>receipt[key]===expected[key]) &&
            receipt.semanticCatalogSha256===profile.semanticCatalogSha256 &&
            receipt.exportPin && receipt.exportPin.sha256===sha256 && receipt.exportPin.byteLength===size &&
            /^ntfs:[a-f0-9]{16}:[a-f0-9]{32}$/.test(receipt.exportPin.objectId),
            "ZTF_PJSR_XSPD_EXPORT_RECEIPT");
        ordinal++;
        pending=false;
        return receipt;
    }
    return Object.freeze({prepareSpectralProfile,readSpectralProfile});
}

if(typeof module!=="undefined") module.exports={bindZtfSpectralExports};
