"""Compose the SPFC profile checks into the pinned candidate driver."""
from hashlib import sha256
from pathlib import Path
import sys

SRC=Path("O:/BKL046-MARS-ZTF-Orion-Ricevuta-Gaia-v6-20261207/candidata")
PROFILE=Path("O:/BKL046-MARS-ZTF-Profilo-XSPD-20261207/verifica.py")


def load(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw.decode()


def once(text,before,after):
    if text.count(before)!=1:
        raise ValueError(f"Anchor differs: {before!r}")
    return text.replace(before,after)


def assemble(dest):
    bundle=load(SRC/"bundle-pjsr.js","6cef69a1bf4179ea54807d35599328cb0f8c14dd771792d69f663fd181db67f4")
    driver=load(SRC/"chiamante.js","20147a972757e7c607ce20c065c70dc887d812805687f5ef199f43c32df3da2f")
    test=load(SRC/"collauda.cjs","b61584efc3297867485ae451843bf3315abdfceaaa7a6bc3db1fa71284695cff")
    verifier=load(PROFILE,"a418c79fb78a323fb37684f8af9c0a1c868ad59e68cca4278e5c42b928a2b078")
    driver=once(driver,"    let used = false, channel = null, consent = null;",
                "    let used = false, channel = null, consent = null, spectralProfile = null;")
    driver=once(driver,"                const capture=library.captureSpfc(descriptor,parent.spfcHooks(scope,field,descriptor));",'''
                if (spectralProfile === null) {
                    ztfRequire(field==="Orion" && typeof parent.prepareSpectralProfile==="function",
                        "ZTF_PJSR_XSPD_PREPARATION_REQUIRED");
                    const profile=parent.prepareSpectralProfile(scope,plan);
                    ztfRequire(profile && profile.grayFilterName===filter && profile.deviceQECurveName===qe &&
                        profile.spectralFragmentSha256==="88bc5c5e97a7dcf91de3dc56fa9c75c75ea7f58a6e7cf5ff195bbd129a857007" &&
                        profile.qeUnitary===true && digest.test(profile.semanticCatalogSha256),
                        "ZTF_PJSR_XSPD_PREPARATION_DIFFERS");
                    spectralProfile=Object.freeze({...profile});
                    live(field);
                }
                const hooks=parent.spfcHooks(scope,field,descriptor);
                let readCount=0;
                const capture=library.captureSpfc(descriptor,{...hooks,
                    assertEffectiveSpectra(item,process) {
                        live(field);
                        const phase=["before","after"][readCount++];
                        ztfRequire(phase && item===descriptor && typeof parent.readSpectralProfile==="function",
                            "ZTF_PJSR_XSPD_READBACK_REQUIRED");
                        const binding={...scope,field,invocation:fields[field].invocation,phase,
                            descriptorSha256:orion.descriptorSha256,nonce:orion.nonce};
                        const current=parent.readSpectralProfile(binding,spectralProfile);
                        ztfRequire(current && Object.keys(binding).every(key=>current[key]===binding[key]) &&
                            current.semanticCatalogSha256===spectralProfile.semanticCatalogSha256 &&
                            current.grayFilterName===filter && current.deviceQECurveName===qe &&
                            current.qeUnitary===true &&
                            hooks.assertEffectiveSpectra(item,process)===true,
                            "ZTF_PJSR_XSPD_READBACK_DIFFERS");
                        live(field);
                        return true;
                    }
                });
                ztfRequire(readCount===2,"ZTF_PJSR_XSPD_READBACK_COUNT");'''.strip("\n"))

    test=once(test,'const fs=require("node:fs");','''
const fs=require("node:fs");
const path=require("node:path");
const {execFileSync}=require("node:child_process");
function verifyProfile(mode,payload) {
    return JSON.parse(execFileSync(process.env.DSG_TEST_PYTHON,
        ["-I","-S","-B",path.join(__dirname,"verifica.py"),mode],
        {input:payload===undefined?undefined:JSON.stringify(payload),timeout:5000,maxBuffer:4*1024*1024}));
}
const evidence=verifyProfile("fixture");
const exportsForTest={before:evidence.baseline,after:evidence.readback,fragment:evidence.fragment};
const xspd=verifyProfile("after",exportsForTest).proof;
assert.equal(xspd.qeUnitary,true);
const storedXspd=Buffer.from(JSON.stringify(xspd)).toString("base64");'''.strip("\n"))
    test=once(test,'        captureSpfc(item){counters.calls.push("SPFC:"+item.field);return item;},','''
        captureSpfc(item,hooks){
            counters.calls.push("SPFC:"+item.field);
            hooks.assertEffectiveSpectra(item,{});
            if(mode!=="xspdMissingAfter") hooks.assertEffectiveSpectra(item,{});
            return item;
        },'''.strip("\n"))
    test=once(test,'        spfcHooks(){return {};},','''
        prepareSpectralProfile(){
            counters.xspdInit=(counters.xspdInit||0)+1;
            return mode==="xspdMismatchedFilter"?{...xspd,grayFilterName:"other"}:xspd;
        },
        readSpectralProfile(binding,original){
            counters.xspdReads=(counters.xspdReads||[]).concat(binding.field+":"+binding.phase);
            assert.equal(original.semanticCatalogSha256,xspd.semanticCatalogSha256);
            if(mode==="xspdQeDrift" && binding.field==="M20" && binding.phase==="after"){
                assert.equal(verifyProfile("live",{...exportsForTest,after:evidence.altered,receipt:storedXspd}).error,
                    "ZTF_PROFILE_CATALOG_READBACK");
                return null;
            }
            if(mode==="ok"){
                assert.equal(verifyProfile("live",{...exportsForTest,after:evidence.regenerated,receipt:storedXspd}).proof,true);
            }
            return {...binding,...xspd,session:mode==="xspdWrongSession"?binding.session+1:binding.session};
        },
        spfcHooks(){return {assertEffectiveSpectra(){return true;}};},'''.strip("\n"))
    test=once(test,'const ok=simulate("ok");','''
const xspdCases=[
    ["xspdMismatchedFilter","ZTF_PJSR_XSPD_PREPARATION_DIFFERS",["Gaia"]],
    ["xspdWrongSession","ZTF_PJSR_XSPD_READBACK_DIFFERS",["Gaia","SPFC:Orion"]],
    ["xspdMissingAfter","ZTF_PJSR_XSPD_READBACK_COUNT",["Gaia","SPFC:Orion"]],
    ["xspdQeDrift","ZTF_PJSR_XSPD_READBACK_DIFFERS",["Gaia","SPFC:Orion","MGC:Orion","apply:Orion","SPFC:M20"]],
];
for(const [mode,reason,sequence] of xspdCases) {
    const fixture=simulate(mode);
    assert.throws(fixture.execute,{message:reason});
    assert.deepEqual(fixture.counters.calls,sequence);
    assert.ok(!fixture.counters.receiptRead);
}
const ok=simulate("ok");'''.strip("\n"))
    test=once(test,'assert.equal(ok.execute().m20,"NO_COVERAGE_EVIDENCE_COLLECTED_REVIEW_PENDING");',
              'assert.equal(ok.execute().m20,"NO_COVERAGE_EVIDENCE_COLLECTED_REVIEW_PENDING");\n'
              'assert.equal(ok.counters.xspdInit,1);\n'
              'assert.deepEqual(ok.counters.xspdReads,["Orion:before","Orion:after","M20:before","M20:after"]);')
    test=once(test,"    gaiaCaptureFailures,gaiaExactCaptureChecked:true,",
              "    gaiaCaptureFailures,gaiaExactCaptureChecked:true,xspdCases:xspdCases.map(row=>row[0]),"
              "xspdSemanticSha256:xspd.semanticCatalogSha256,")
    files={"bundle-pjsr.js":bundle,"chiamante.js":driver,"candidata-pjsr.js":bundle+"\n"+driver,
           "collauda.cjs":test,"verifica.py":verifier,
           "geometria-coni.json":load(SRC/"geometria-coni.json","16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740"),
           "riferimento-orientamento.json":load(SRC/"riferimento-orientamento.json","f91aa4e7ddeef5c10cc1aabbf1808cef700bc62fc811c75ee5a7523e532a1725")}
    dest.mkdir()
    for name,value in files.items():
        with (dest/name).open("xb") as stream:
            stream.write(value.encode())


if __name__=="__main__":
    assemble(Path(sys.argv[1]))
