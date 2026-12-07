"""Freeze complementary evidence for independent review of the MARS Orion/M20 candidate."""
from hashlib import file_digest,sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys

PINS = {
    "rules":"c63ca45bdb90fea1ee673b67ad6f4b12f465199653fa778dc1682b111c9424ea",
    "evaluator":"fcad8d7f94b36b99ee754f10cf0f40978da20f14aa21ef1d42c9af9e04cdf3b7",
    "interleaved":"308b25d4b6b4e019480d2122bfa9209885531cb5b9b59b3d1e18bb3b581633a4",
    "orionEvaluator":"1ef1e475a85a202aab294b3bd666de63be608a4e3a9508ab37bb58c09d058b56",
    "subject":"8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9",
    "inputReceipt":"6e343fe3e403e11dcc9625df754c0c4442297a9841cb572881d00a9ad38f9973",
    "gridReceipt":"f1d7cb63e880b402149f630622ff72dec8d93f6dd097a69aaba587a09a07fae0",
    "catalogReceipt":"2becade9fd0f63154675f1cf99ec00bec0b5628590e7d52090863f393b966bad",
}
FAMILY = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
GUARDS = ("originalProcessVerified","terminalRereadVerified","ordinaryExitVerified","releaseVerified")

def read(path,key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"{path.name}: pin differs")
    return json.loads(raw)

def product_bytes(path, known):
    before = path.stat()
    with path.open("rb") as stream:
        opened = path.stat()
        if (opened.st_ino,opened.st_size,opened.st_mtime_ns)!=(before.st_ino,before.st_size,before.st_mtime_ns):
            raise ValueError("Catalog changed before read")
        digest = file_digest(stream,"sha256").hexdigest()
    after = path.stat()
    if (after.st_ino,after.st_size,after.st_mtime_ns)!=(before.st_ino,before.st_size,before.st_mtime_ns):
        raise ValueError("Catalog changed during read")
    if (digest,after.st_size)!=(known["catalogSha256"],known["bytes"]):
        raise ValueError("Catalog differs from frozen subject")
    return {"sha256":digest,"bytes":after.st_size,"nativeOpened":False}

def m20_controls(evaluator):
    identity = dict(request="r",reservation="l",session=2,invocation="i",nonce="d"*32,
                    descriptorSha256="a"*64,continuationStartSha256="b"*64,claimSha256="c"*64)
    receipt = dict(schema="BKL046_ZTF_M20_TERMINAL_RECEIPT_V2",operation=FAMILY,field="M20",
                   outcome="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW",**identity)
    states = []
    for bits in product((False,True),repeat=len(GUARDS)):
        evidence = {**identity,**dict(zip(GUARDS,bits,strict=True))}
        verdict = evaluator["m20"](receipt,evidence)
        expected = receipt["outcome"] if all(bits) else "INCONCLUSIVE_NATIVE_CUSTODY_INCOMPLETE"
        if verdict != expected:
            raise ValueError("Failed custody combination")
        states.append({"guards":dict(zip(GUARDS,bits,strict=True)),"verdict":verdict})
    full = {**identity,**dict.fromkeys(GUARDS,True)}
    wrong = {}
    for key in identity:
        altered = {**full,key:3 if key=="session" else "different"}
        wrong[key] = evaluator["m20"](receipt,altered)
        if wrong[key]!="INCONCLUSIVE_MISSING_CUSTODY_BINDING":
            raise ValueError(f"Accepted wrong {key}")
    return {"guardCombinations":states,"mismatchedIdentityCases":wrong,"simulatedEvidence":True}

def main(base, sources, catalog, out):
    subj = read(base/"BKL046-MARS-ZTF-soggetto-scientifico-v3-20261206"/"soggetto-v3.json","subject")
    raw = read(base/"BKL046-MARS-ZTF-Preflight-Input-20261207"/"riscontro.json","inputReceipt")
    grid = read(base/"BKL046-MARS-ZTF-Orion-Griglia-Subpixel-20261207"/"riscontro.json","gridReceipt")
    known = read(base/"BKL046-MARS-DR2-verifica-catalogo-v1"/"riscontro.json","catalogReceipt")
    angles = base/"BKL046-MARS-ZTF-Tolleranza-Angoli-Intermedi-20261207"/"riscontro.json"
    if (subj["operation"]!=FAMILY or raw["operation"]!=FAMILY or subj["nativeExecutionAuthority"]
            or subj["nativeAcceptanceLimitsApproved"] or raw["nativeCatalogProfileObserved"]
            or raw["nativeFilterAndQeObserved"] or raw["admissionRequested"] or raw["pixInsightStarted"]
            or raw["scientificClosures"] or grid["scientificClosures"] or known["pixelPayloadDecoded"]):
        raise ValueError("Candidate evidence promoted or differs")
    script = sources/"valuta-orion.py"
    if sha256(script.read_bytes()).hexdigest()!=PINS["orionEvaluator"]:
        raise ValueError("Orion evaluator changed")
    module = runpy.run_path(str(script))
    rules, evaluator, expanded = module["load"](sources/"criteri.json",sources/"valuta.py",angles)
    table = module["build"](rules,expanded)
    evaluated = module["test"](rules,evaluator,table)
    if rules["operation"]!=FAMILY or table["thresholdsApproved"]:
        raise ValueError("Candidate model authority differs")
    evidence = {
        "schema":"BKL046_MARS_ZTF_EVIDENCE_BINDING_FOR_INDEPENDENT_REVIEW_V1","operation":FAMILY,"pins":PINS,
        "offlineCatalog":product_bytes(catalog,known),"inputReceiptFiles":raw["fileCount"],
        "inputReceiptBytes":raw["totalBytesRead"],"orionSensitivity":table,"orionReplay":evaluated,
        "m20Replay":m20_controls(evaluator),
        "nativeObservationsStillRequired":[
            "Exact graphical launcher approval and common R4 admission.",
            "Loaded Gaia DR3/SP inventory, actual response and QE, and original post-SPFC output.",
            "Orion geometry, photometry, PSF and background on the original output and support.",
            "M20 atlas-specific diagnosis with unchanged references and verified original process exit and release."
        ],
        "approvalGranted":False,"admissionRequested":False,"pixInsightStarted":False,"scientificClosures":0}
    with out.open("x",encoding="utf-8",newline="\n") as writer:
        writer.write(json.dumps(evidence,sort_keys=True,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
