from hashlib import sha256
import json
from pathlib import Path
import sys

STORE, OLD, R4, DEST = map(Path, sys.argv[1:])
SCIENCE = "BKL046-MARS-ZTF-soggetto-scientifico-20261204"
CHAIN = "BKL046-MARS-ZTF-terminale-R4-replica-20261204"
OPERATION = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
HISTORICAL = "BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"
OLD_DESCRIPTOR = "87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32"
EXE_PIN = "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
BUNDLE_PIN = "95d1db441562a8c775a644a16445b801cc9ef0049ee7b698d66a3a2b7ea4c038"


def sha(data):
    return sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"),allow_nan=False).encode("ascii")


def checked(path, expected):
    raw=path.read_bytes()
    if sha(raw)!=expected:
        raise ValueError(f"{path.name} differs")
    return raw


def exact(source, old, new):
    if source.count(old)!=1:
        raise ValueError(f"Unknown code seam: {old}")
    return source.replace(old,new)


def create():
    scientific=checked(STORE/SCIENCE/"soggetto.json",
                       "4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994")
    evidence=checked(STORE/CHAIN/"riscontro.json",
                     "8097338363ea090877efb3e14986228e291e49f2baacbae72120e331464b1ca9")
    pjsr=checked(STORE/CHAIN/"pjsr/candidata-pjsr.js",BUNDLE_PIN)
    old=checked(OLD/"autorita.cjs","1d5353062795db86d35e3dc35e8c83e7822f9f9c715cf55bd2ccf2d1fb80b325").decode()
    proof=checked(OLD/"collauda.cjs","493512e95cc8c3ffb4a5351679ac517356a98a218f36519ed4169d5276b9d8ea").decode()
    checked(Path("C:/Program Files/PixInsight/bin/PixInsight.exe"),EXE_PIN)
    install=(R4/"MANIFEST-R4.json").read_bytes()
    if json.loads(evidence)["installedCoordinatorSha256"]!=sha((R4/"coordinator.py").read_bytes()):
        raise ValueError("Installed coordinator differs")
    # The identifier belongs only to a fixture. No production slot is assigned.
    descriptor=encode(dict(schema="ZTFR4_SCIENTIFIC_AUTHORITY_REVIEW_DRAFT_V1",operation=OPERATION,
                           host="DSG-SHARED",closureReadbackRequired=True,
                           designSha256=sha(scientific),replicaEvidenceSha256=sha(evidence),
                           pjsrSha256=sha(pjsr),r4ManifestSha256=sha(install),pixInsightSha256=EXE_PIN,
                           fixtureSlot=1,productionQualified=False))
    pin=sha(descriptor)
    store_path=OLD.parent/"BKL046-MARS-DECam-Gaia-autorita-v1/consumo.cjs"
    original_store_pin="1285ec087137ab29f768c138020b803f8d5435bb7c3ef2c0e4d5180664a97432"
    store=checked(store_path,original_store_pin).decode()
    store=exact(store,HISTORICAL,OPERATION)
    store=exact(store,"DECAM_GAIA_ENROLLMENT_CONSUMED_V1","ZTF_SCIENCE_ENROLLMENT_CONSUMED_V1")
    proof=exact(proof,"O:/BKL046-MARS-DECam-Gaia-autorita-v1/consumo.cjs","./consumo.cjs")
    proof=exact(proof,"const store='./consumo.cjs';","const store=path.join(__dirname,'consumo.cjs');")
    proof=exact(proof,original_store_pin,sha(store.encode()))
    old, proof=(text.replace(HISTORICAL,OPERATION).replace(OLD_DESCRIPTOR,pin)
                       .replace("DECAM_SCIENCE_","ZTF_SCIENCE_") for text in (old,proof))
    old=exact(old,"slot:221","slot:1")
    proof=exact(proof,"const slot=221;","const slot=1;")
    old=exact(old,'''            'MARS_AUTH_CLOSE_TERMINAL');
        live(request.reservation);''',
                  '''            'MARS_AUTH_CLOSE_TERMINAL');
        if (terminal.readbackVerified!==true || !pin.test(terminal.receiptReadSha256) ||
            !pin.test(terminal.continuationStartSha256) ||
            terminal.outcome!=="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW")
            throw Error("MARS_AUTH_CLOSE_TERMINAL_READBACK");
        live(request.reservation);
        return canonical({receiptReadSha256:terminal.receiptReadSha256,
            continuationStartSha256:terminal.continuationStartSha256,outcome:terminal.outcome});''')
    old=exact(old,"binding=null, baseline=null;","binding=null, terminalBinding=null, baseline=null;")
    old=exact(old,"        observeClose(request);","        terminalBinding=observeClose(request);")
    old=exact(old,"        observeClose(binding);",'''        if (observeClose(binding)!==terminalBinding)
            throw Error("MARS_AUTH_CLOSE_TERMINAL_READBACK_DRIFT");''')
    close_marker="        bindingSha256:close.bindingSha256,operation,reservation,request:close.request,nonce:close.nonce,slot,session:2};"
    proof=exact(proof,close_marker,'''        bindingSha256:close.bindingSha256,operation,reservation,request:close.request,nonce:close.nonce,slot,session:2,
        readbackVerified:true,receiptReadSha256:h("fixture readback"),continuationStartSha256:h("fixture continuation"),
        outcome:"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"};''')
    proof=exact(proof,"launcherSha256:h(fs.readFileSync(process.argv[2]))",
                        "launcherSha256:h(fs.readFileSync(path.join(__dirname,'autorita.cjs')))")
    proof=exact(proof,"r4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150'",
                        f"r4ManifestSha256:'{sha(install)}'")
    proof=exact(proof,"evidenceSha256:'66a883bd13a044554da1c65fde38009558797ae2c5696c31dff9693c15fc752d'",
                        f"evidenceSha256:'{sha(evidence)}'")
    marker="    test('wrong-review',f=>{"
    proof=exact(proof,marker,'''    test('historical-subject-domain',f=>{
        const prior=raw({schema:'DECAM_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1',
            operation:'BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001',host,launcherComplete:true,...program});
        assert.throws(()=>openAuthority({...f.inputs,subjectRaw:prior,subjectSha256:h(prior)}),/MARS_AUTH_SUBJECT_SCOPE/);
    });
    test('wrong-descriptor',f=>{
        const prior=raw({schema:'ZTF_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1',operation,host,launcherComplete:true,
            ...program,descriptorSha256:'0'.repeat(64)});
        assert.throws(()=>openAuthority({...f.inputs,subjectRaw:prior,subjectSha256:h(prior)}),/MARS_AUTH_SUBJECT_SCOPE/);
    });
    test('missing-readback',f=>{
        const authority=running(f);f.terminal.readbackVerified=false;
        assert.throws(()=>authority.close(f.close,f.permit(f.close)),/MARS_AUTH_CLOSE_TERMINAL_READBACK/);
    });
    test('readback-lost-after-permit',f=>{
        const authority=running(f);const packet=authority.close(f.close,f.permit(f.close));
        f.terminal.receiptReadSha256=null;
        assert.throws(()=>authority.consumeClose(packet,f.close),/MARS_AUTH_CLOSE_TERMINAL_READBACK/);
    });
    test('readback-drift-after-permit',f=>{
        const authority=running(f);const packet=authority.close(f.close,f.permit(f.close));
        f.terminal.receiptReadSha256=h("foreign receipt");
        assert.throws(()=>authority.consumeClose(packet,f.close),/MARS_AUTH_CLOSE_TERMINAL_READBACK_DRIFT/);
    });
    test('inconclusive-terminal',f=>{
        const authority=running(f);f.terminal.outcome="INCONCLUSIVE_MISSING_DIAGNOSTIC";
        assert.throws(()=>authority.close(f.close,f.permit(f.close)),/MARS_AUTH_CLOSE_TERMINAL_READBACK/);
    });
'''+marker)
    DEST.mkdir()
    for name,payload in {"autorita.cjs":old.encode(), "collauda.cjs":proof.encode(),
                         "consumo.cjs":store.encode(), "descrittore-revisione.json":descriptor}.items():
        path=DEST/name
        with path.open("xb") as stream:
            stream.write(payload)
        checked(path,sha(payload))

if __name__=="__main__":
    create()
