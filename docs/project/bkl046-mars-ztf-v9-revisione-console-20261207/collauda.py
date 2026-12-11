"""Check candidate extraction and independent reviewer signatures on synthetic logs."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from diagnostica import ATLAS_SHA256,FAMILY
from revisione_console import TrustedConsoleReview,matching_excerpt
from diagnostica import canonical

NODE=Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
NODE_PIN="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
HEADER=b"[2026-12-07T09:00:00.041Z] <end><cbr>* Searching for MARS reference data:<update>\r\n"
MESSAGE=b"2026-12-07 09:00:00.242 *** Error: No reference data found for filter 'R'.\r\n"
console=HEADER+MESSAGE
assert matching_excerpt(console)["offset"]==console.index(b"No reference")
cases={
    "wrongFilter":HEADER+MESSAGE.replace(b"'R'",b"'G'"),
    "unrelatedError":HEADER+b"Critical error: bad astrometric solution\n",
    "partialCoverage":HEADER+b"The MARS reference data for filter 'R' cover only 31.0% of the image.\n"+MESSAGE,
    "mosaic":HEADER+b"Composing a reference mosaic of MARS images\n"+MESSAGE,
    "noSearch":MESSAGE,
    "multipleDiagnostics":HEADER+MESSAGE+MESSAGE,
    "outOfOrder":MESSAGE+HEADER,
    "quotedMessage":HEADER+b"Printed example: No reference data found for filter 'R'.\n",
    "wrongFile":HEADER+b"The specified MARS database file does not exist: file.xmars\n"+MESSAGE,
}
for name,body in cases.items():
    assert matching_excerpt(body) is None,name
fixture=r"""
const c=require("node:crypto");
const {publicKey,privateKey}=c.generateKeyPairSync("ed25519");
const reviewer="testimone-indipendente";
const sort=x=>x===null||typeof x!=="object"?x:Array.isArray(x)?x.map(sort):
    Object.fromEntries(Object.keys(x).sort().map(key=>[key,sort(x[key])]));
const encode=x=>Buffer.from(JSON.stringify(sort(x)),"utf8");
const trust=encode({schema:"BKL046_M20_DIAGNOSTIC_TRUST_V1",reviewer,
    publicKey:publicKey.export({format:"der",type:"spki"}).toString("base64")});
console.log(trust.toString("base64"));
const lines=require("node:readline").createInterface({input:process.stdin});
lines.once("line",raw=>{
    const body={...JSON.parse(raw),schema:"BKL046_M20_DIAGNOSTIC_REVIEW_V1",reviewer};
    const signature=c.sign(null,encode(body),privateKey).toString("base64");
    console.log(encode({body,signature}).toString("base64"));
    lines.close();
});
"""
expected=dict(operation=FAMILY,field="M20",stage="POST_SPFC_BEFORE_MGC",channel="R",session=2,pid=972,
    processCreationFiletime=134400000000000000,reservation=str(uuid4()),request="test-review",invocation="m20-witness",
    atlasSha256=ATLAS_SHA256,inputSha256="895e8de4205e0fef17169a02d806494a770008f81b6bd631a5f482d4d627cb79",
    continuationStartSha256="f"*64)
window=dict(startOrdinal=9,endOrdinal=10)
source=Path("O:/BKL046-MARS-ZTF-riscontro-terminale-M20-20261204/verifica.py")
raw=source.read_bytes()
assert sha256(raw).hexdigest()=="09cd6504a8cf95da87d07015c5ce1e82cf1aebe8f06d9d22068752cc356b265c"
namespace={"__file__":str(source),"__name__":"m20_terminal_reference"}
previous=sys.argv
try:
    sys.argv=[str(source),*[str(HERE)]*4]
    exec(compile(raw,str(source),"exec"),namespace)
finally:
    sys.argv=previous

with subprocess.Popen([str(NODE),"-e",fixture],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as reviewer:
    trust=b64decode(reviewer.stdout.readline().strip(),validate=True)
    verify_script=HERE/"verifica-firma.cjs"
    settings=dict(verifier=verify_script,verifier_sha256=sha256(verify_script.read_bytes()).hexdigest(),
                  node=NODE,node_sha256=NODE_PIN,trust=trust,trust_sha256=sha256(trust).hexdigest())
    calls=[]
    def request(body,excerpt):
        calls.append(body)
        assert excerpt==b"No reference data found for filter 'R'."
        assert body["inputSha256"]==expected["inputSha256"]
        assert body["geometryEvidenceSha256"] and body["moduleSha256"]
        reviewer.stdin.write(canonical(body)+"\n")
        reviewer.stdin.flush()
        return b64decode(reviewer.stdout.readline().strip(),validate=True)

    def bind(callback):
        return TrustedConsoleReview(request_review=callback,descriptor_sha256="b"*64,signed_binding_sha256="c"*64,
            verifier_settings=settings,read_live=lambda keys,span:keys==expected and span==window)

    review=bind(request)
    statement=review.review_console(expected,window,console)
    before=b"unchanged snapshot"
    artifacts={role:dict(identity=index,bytes=value) for index,(role,value)
               in enumerate((("before",before),("after",before),("console",console)))}
    pins={role:dict(sha256=sha256(value["bytes"]).hexdigest(),byteLength=len(value["bytes"]))
          for role,value in artifacts.items()}
    packet={**expected,**window,"attempted":True,"modelValid":False,"unexpectedModelFile":False,
            "treatmentPublished":False,"artifacts":pins,"independentDiagnostic":statement}
    verify=namespace["verify_terminal"]
    assert verify(expected,packet,artifacts,review.verify_diagnostic)=="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"
    assert verify(expected,{**packet,"modelValid":True},artifacts,review.verify_diagnostic)=="UNEXPECTED_MODEL_OUTCOME"
    assert len(calls)==1
    assert review.verify_diagnostic(expected,window,statement,b"altered") is False
    withheld=bind(lambda *_:None)
    assert withheld.review_console(expected,window,console) is None
    assert verify(expected,{**packet,"independentDiagnostic":None},artifacts,withheld.verify_diagnostic)==\
            "INCONCLUSIVE_MISSING_DIAGNOSTIC"
    reviewer.stdin.close()
    assert reviewer.wait(timeout=4)==0 and not reviewer.stderr.read()
print(json.dumps(dict(syntheticConsole=True,approvedFixtureOutcome="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW",
    negativeConsoleCases=list(cases),unsignedObservationInconclusive=True,unexpectedModelRefused=True,
    alteredExcerptRefused=True,geometryAndModulePinned=True,productionReviewerQualified=False,
    nativeAdmission=False,pixInsightStarted=False,scientificClosures=0)))
