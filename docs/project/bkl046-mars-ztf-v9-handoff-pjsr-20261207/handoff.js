"use strict";

function bindCustodiedZtfHandoff(receipt, library, parent, runtime) {
    const entryPin="ac33cabfbdb7ffa43f3b256c13a090fe80b63f48a4dba73bd438afb762dd7523";
    const descriptorPin="3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7";
    const operation="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC";
    const hashPattern=/^[a-f0-9]{64}$/;
    const uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
    const pipePrefix="\\\\.\\pipe\\BKL046-MARS-PIPE-";
    const fields=["Orion","M20"];
    function requireHandoff(condition,reason) {
        if(!condition) throw Error(reason);
    }
    function pipe(value) {
        return typeof value==="string" && value.startsWith(pipePrefix) &&
            /^[a-f0-9]{32}$/.test(value.slice(pipePrefix.length));
    }
    requireHandoff(receipt && typeof receipt==="object" &&
        Object.keys(receipt).sort().join()===["bindingSha256","entrySha256","resolvedPlanSha256","root"].join() &&
        receipt.entrySha256===entryPin && [receipt.bindingSha256,receipt.resolvedPlanSha256].every(x=>hashPattern.test(x)),
        "ZTF_HANDOFF_RECEIPT");
    const {root,bindingSha256,resolvedPlanSha256}=receipt;
    const segments=typeof root==="string"?root.split("/"):[];
    requireHandoff(segments.length>=3 && segments[0]==="O:" &&
        segments.slice(1).every(part=>part.length>0 && part!=="." && part!==".." && !/[\\:<>|?*"\x00-\x1f]/.test(part)) &&
        uuid.test(segments[segments.length-1]),"ZTF_HANDOFF_ROOT");
    requireHandoff(parent && typeof parent.assertAuthorizedHandoff==="function" &&
        typeof parent.assertCurrentAdmission==="function","ZTF_HANDOFF_PARENT");

    function readPinned(name,expected,cap) {
        const path=root+"/"+name;
        const size=new FileInfo(path).size;
        requireHandoff(Number.isSafeInteger(size) && size>0 && size<=cap,"ZTF_HANDOFF_FILE_LENGTH:"+name);
        const raw=File.readFile(path);
        requireHandoff(raw.length===size && new CryptographicHash(CryptographicHash.SHA256).hash(raw).toHex()===expected,
            "ZTF_HANDOFF_FILE_PIN:"+name);
        return raw;
    }

    let used=false;
    return function executeCustodiedHandoff() {
        requireHandoff(!used,"ZTF_HANDOFF_REPLAY");
        used=true;
        const binding=JSON.parse(readPinned("piano-firmato.json",bindingSha256,64*1024).toString());
        const plan=JSON.parse(readPinned("piano-risolto.json",resolvedPlanSha256,128*1024).toString());
        const scope=Object.freeze({...plan.scope});
        requireHandoff(binding.operation===operation && scope.operation===operation &&
            binding.entrySha256===entryPin && binding.workRoot===root &&
            binding.reservation===scope.reservation && root.endsWith("/"+scope.reservation) &&
            binding.session===scope.session && Number.isSafeInteger(scope.session) && scope.session>0 &&
            binding.request===scope.request && binding.subjectSha256===scope.subjectSha256 &&
            binding.descriptorSha256===descriptorPin && plan.launchDescriptorSha256===descriptorPin &&
            plan.signedBindingSha256===bindingSha256 && /^[a-f0-9]{32}$/.test(binding.nonce) && binding.nonce===plan.nonce &&
            pipe(binding.endpoint) && pipe(binding.xspdEndpoint) && binding.endpoint!==binding.xspdEndpoint &&
            binding.endpoint===plan.endpoint && binding.xspdEndpoint===plan.xspdEndpoint &&
            plan.xspd.directory===root+"/" && plan.xspd.reservation===scope.reservation &&
            plan.xspd.slot===binding.profileSlot &&
            fields.every(field=>plan.fields[field].invocation===binding.invocations[field]),
            "ZTF_HANDOFF_PLAN_SCOPE");
        const proof=Object.freeze({entrySha256:entryPin,bindingSha256,resolvedPlanSha256,
            descriptorSha256:descriptorPin,root,nonce:plan.nonce});
        requireHandoff(parent.assertAuthorizedHandoff(scope,proof)===true &&
            parent.assertCurrentAdmission(scope)===true,"ZTF_HANDOFF_ADMISSION");
        readPinned("candidata-pjsr.js",entryPin,256*1024);
        requireHandoff(parent.assertCurrentAdmission(scope)===true,"ZTF_HANDOFF_ADMISSION");
        return bindZtfPjsrEntry(plan,library,parent,runtime)();
    };
}
