"""Run signed M20 diagnostic checks through the existing terminal verifier."""
from hashlib import sha256
import ctypes as ct
from ctypes import wintypes as w
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
O=Path("O:/")
R=O/"BKL046-MARS-ZTF-V9-Conferma-R4-Integrata-20261207/replica"
node=Path(sys.argv[1])
bridge=runpy.run_path(str(HERE/"diagnostica.py"))
verifier=HERE/"verifica-firma.cjs"
node_sha=sha256(node.read_bytes()).hexdigest()
verifier_sha=sha256(verifier.read_bytes()).hexdigest()
canonical=bridge["canonical"]
digest=bridge["digest"]


def load(path,pin):
    raw=path.read_bytes()
    assert digest(raw)==pin
    code={"__name__":"m20_diagnostic_fixture","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),code)
    return code


r4=load(R/"fonte_r4.py","51b1742f1382f90c47a7674d79b35ea1391c90c955ff0d91223e3cb126871f08")
custody=load(R/"custodia_ztf.py","d4e34a1738a99cd7859d3da291a59237e736de6fbd79edf28e02df985446b8ea")
custody["ARTIFACTS"].update({"before":("before.xisf",80*1024**2),"after":("after.xisf",80*1024**2)})
locks=load(O/"BKL046-MARS-DECam-Gaia-custodia-v1/custodia_gaia.py",
    "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d")
safe,api=locks["load_windows_io"](O/"BKL051-F06-bootstrap-compose-v1/package")
terminal=O/"BKL046-MARS-ZTF-riscontro-terminale-M20-20261204/verifica.py"
prior=sys.argv
try:
    sys.argv=[prior[0],str(O),str(O),str(O),str(HERE)]
    evaluator=load(terminal,"09cd6504a8cf95da87d07015c5ce1e82cf1aebe8f06d9d22068752cc356b265c")
finally:
    sys.argv=prior

KEYGEN=r"""
const fs=require("node:fs"), c=require("node:crypto");
const body=JSON.parse(fs.readFileSync(0,"utf8"));
const canon=value=>value===null||typeof value!=="object"?JSON.stringify(value):
    Array.isArray(value)?"["+value.map(canon).join(",")+"]":"{"+Object.keys(value).sort()
    .map(key=>JSON.stringify(key)+":"+canon(value[key])).join(",")+"}";
const key=c.generateKeyPairSync("ed25519");
const bad=c.generateKeyPairSync("ed25519");
const reviewer="Independent-M20-Lab";
const trust={schema:"BKL046_M20_DIAGNOSTIC_TRUST_V1",reviewer,
    publicKey:key.publicKey.export({type:"spki",format:"der"}).toString("base64")};
const prepared={...body,schema:"BKL046_M20_DIAGNOSTIC_REVIEW_V1",reviewer};
const sign=(row,signer)=>canon({body:row,signature:c.sign(null,Buffer.from(canon(row)),signer.privateKey).toString("base64")});
console.log(JSON.stringify({trust:canon(trust),good:sign(prepared,key),
    wrongKey:sign(prepared,bad),
    wrongBinding:sign({...prepared,signedBindingSha256:"0".repeat(64)},key),
    wrongIdentity:sign({...prepared,processCreationFiletime:"1"},key),
    wrongWindow:sign({...prepared,startOrdinal:prepared.startOrdinal+1},key)}));
"""


def original_process(process):
    kernel=r4["kernel"]
    times=[w.FILETIME() for _ in range(4)]
    session=w.DWORD()
    if not kernel.GetProcessTimes(int(process._handle),*(ct.byref(it) for it in times)) or not kernel.ProcessIdToSessionId(process.pid,ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    mark=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime
    return r4["ProcessWitness"](process.pid,mark,session.value)


def attempt(case,base):
    root=base/str(uuid4())
    root.mkdir()
    witness=subprocess.Popen([sys.executable,"-I","-S","-B","-c","input()"],stdin=subprocess.PIPE,text=True)
    original=original_process(witness)
    scope=dict(operation=bridge["FAMILY"],request="m20-diagnostic-fixture",reservation=root.name,session=original.session)
    slot={**scope,"field":"M20","invocation":"m20-fixture"}
    expected={**slot,"pid":original.pid,"processCreationFiletime":original.creation,"stage":"POST_SPFC_BEFORE_MGC",
         "atlasSha256":evaluator["ATLAS"],"channel":"R","continuationStartSha256":"a"*64}
    window=dict(startOrdinal=17,endOrdinal=19)
    ids={}
    files={"before":b"same synthetic snapshot","after":b"same synthetic snapshot","console":
        b"MGC fixture only\n[reviewed laboratory excerpt]\nEnd fixture\n"}
    owner=custody["HeldArtifacts"](root,scope=scope,invocations={"Orion":"orion-fixture","M20":"m20-fixture"},
        safe_path=safe,api=api,assert_live=lambda _:witness.poll() is None,
        attested_identity=lambda _,role,*__:ids[role])
    artifacts={}
    pins={}
    try:
        for role,raw in files.items():
            suffix=custody["ARTIFACTS"][role][0]
            leaf=root/f"stage-2-{suffix}"
            with leaf.open("xb") as file:
                file.write(raw)
            ids[role]=custody["identity"](leaf)
            reread=owner.read(slot,role,len(raw),digest(raw))
            artifacts[role]=dict(bytes=reread,identity=ids[role])
            pins[role]=owner.stage_pin(slot,role)
        text=artifacts["console"]["bytes"]
        excerpt=b"[reviewed laboratory excerpt]"
        review=dict(classification="EXPLICIT_NO_ATLAS_COVERAGE",consoleSha256=digest(text),
            excerptSha256=digest(excerpt),offset=text.index(excerpt),length=len(excerpt))
        descriptor="d"*64
        binding="b"*64
        statement,_=bridge["review_statement"](expected,window,review,text,descriptor_sha256=descriptor,
                                                signed_binding_sha256=binding)
        generated=subprocess.run([str(node),"-e",KEYGEN],input=canonical(statement),capture_output=True,
                                 timeout=10,check=True,text=True)
        signed=json.loads(generated.stdout)
        trust=signed["trust"].encode("ascii")
        envelope=signed.get(case,signed["good"]).encode("ascii")

        def current(current_scope,current_window):
            original.check()
            return case!="lostAdmission" and current_scope==expected and current_window==window

        authority=bridge["SignedDiagnostic"](verifier=verifier,verifier_sha256=verifier_sha,node=node,node_sha256=node_sha,
            trust=trust,trust_sha256="0"*64 if case=="wrongTrust" else digest(trust),
            envelope=envelope,console=text,descriptor_sha256=descriptor,signed_binding_sha256=binding,
            read_live=current)
        if case=="changedExcerpt":
            review={**review,"excerptSha256":"0"*64}
        if case=="genericFailure":
            review={**review,"classification":"RUNTIME_FAILURE"}
        if case=="noReview":
            review=None
        receipt=dict(**expected,**window,attempted=True,treatmentPublished=False,modelValid=False,
                     unexpectedModelFile=False,artifacts=pins,independentDiagnostic=review)
        if case=="unexpectedModel":
            receipt["unexpectedModelFile"]=True
        try:
            outcome=evaluator["verify_terminal"](expected,receipt,artifacts,authority)
        except ValueError as exc:
            outcome=str(exc)
        try:
            with (root/"stage-2-console.txt").open("r+b"):
                pass
        except PermissionError:
            pass
        else:
            raise AssertionError("M20 console was writable before witness exit")
    finally:
        witness.communicate("\n",timeout=10)
        owner.release_original(lambda settled:settled==scope and witness.returncode==0)
        original.close()
    wanted={
        "ordinary":"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW","wrongKey":"M20_DIAG_SIGNATURE",
        "wrongBinding":"M20_DIAG_SCOPE","wrongIdentity":"M20_DIAG_SCOPE","wrongWindow":"M20_DIAG_SCOPE",
        "lostAdmission":"M20_DIAG_REVIEW_AUTHORITY","wrongTrust":"M20_DIAG_TRUST_PIN",
        "changedExcerpt":"M20_DIAGNOSTIC_REVIEW_UNVERIFIED","noReview":"INCONCLUSIVE_MISSING_DIAGNOSTIC",
        "genericFailure":"INCONCLUSIVE_FAILURE_REASON","unexpectedModel":"UNEXPECTED_MODEL_OUTCOME",
    }
    assert outcome==wanted[case],(case,outcome)
    return dict(case=case,outcome=outcome)


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="m20-diag-",dir=HERE) as name:
        modes=("ordinary","wrongKey","wrongBinding","wrongIdentity","wrongWindow","lostAdmission","wrongTrust",
               "changedExcerpt","noReview","genericFailure","unexpectedModel")
        cases=[attempt(mode,Path(name)) for mode in modes]
    print(json.dumps(dict(cases=cases,teamRoleFixture="Ephemeral Ed25519 diagnostic reviewer",
        realWindowsCustody=True,synthesizedConsole=True,productionReviewerPinInstalled=False,
        nativeAdmission=False,pixInsightStarted=False,scientificClosures=0),indent=2))
