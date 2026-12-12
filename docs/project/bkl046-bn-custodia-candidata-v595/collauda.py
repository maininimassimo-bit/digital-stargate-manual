"""Replay the binder against the retained v594 mock and adversarial mutations."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy

parser = ArgumentParser()
parser.add_argument("--binding-code",type=Path,required=True)
parser.add_argument("--classifier",type=Path,required=True)
parser.add_argument("--matrix",type=Path,required=True)
parser.add_argument("--fixture",type=Path,required=True)
args = parser.parse_args()
ns = runpy.run_path(str(args.binding_code))
classifier = runpy.run_path(str(args.classifier))
encode,assemble,digest = (ns[k] for k in ("encode","assemble","digest"))
matrix_raw = args.matrix.read_bytes()
assert sha256(matrix_raw).hexdigest()==ns["MATRIX_PIN"]
matrix = classifier["decode"](matrix_raw)
fixture = classifier["decode"](args.fixture.read_bytes())
assert fixture["kind"]=="fixture"
ctx = {"schema":"BKL046-BN-binding-candidate-v1","kind":"fixture","milestone":"BKL-046",
       "operation":"1"*32,"reservation":"11111111-2222-4333-8444-555555555555",
       "requestSha256":"a"*64,"matrixSha256":ns["MATRIX_PIN"],"captureCodeSha256":ns["CAPTURE_PIN"],
       "originalParent":{"pid":918,"creationFiletime":"134398481352154997"},
       "pixinsight":{"pid":919,"creationFiletime":"134398481370702207"}}
marker = {k:ctx[k] for k in ("operation","reservation","pixinsight","kind")}
marker.update(bindingSha256=digest(encode(ctx)),reportedBuild=1719)
ids = [r["id"] for r in fixture["rows"]]
images = {r["id"]:b"XISF0100"+r["id"].encode() for r in fixture["rows"] if r["processReturned"]}
rows = {r["id"]:encode({"bindingSha256":marker["bindingSha256"],"pixinsight":ctx["pixinsight"],
                        "imageSha256":digest(images[r["id"]]) if r["id"] in images else None,
                        "case":r}) for r in fixture["rows"]}
full = assemble(matrix,classifier,ctx,marker,rows,images)
assert full["completedMatrix"] and not full["nativeAdmissionVerified"]
assert full["classification"]["strictOnly"]==8 and full["classification"]["both"]==16
partial = assemble(matrix,classifier,ctx,marker,{k:rows[k] for k in ids[:3]},
                   {k:images[k] for k in ids[:4]})
assert not partial["completedMatrix"] and partial["completedCaseRecords"]==3 and partial["orphanImageCase"]==ids[3]
errors = {}

def rejection(label,x,y,w,z):
    try:
        assemble(matrix,classifier,x,y,w,z)
    except ValueError as exc:
        errors[label] = str(exc)
    else:
        raise ValueError(f"Undetected defect: {label}")

rejection("reservationChanged",ctx,{**marker,"reservation":"00000000-0000-4000-8000-000000000000"},rows,images)
rejection("reusedPid",ctx,{**marker,"pixinsight":{**ctx["pixinsight"],"creationFiletime":"134398481370702208"}},rows,images)
rejection("missingMiddle",ctx,marker,{k:v for k,v in rows.items() if k!=ids[3]},images)
rejection("imageChanged",ctx,marker,rows,{**images,ids[0]:images[ids[0]]+b"x"})
swapped = json.loads(rows[ids[0]])
swapped["bindingSha256"] = "b"*64
rejection("caseFromAnotherRun",ctx,marker,{**rows,ids[0]:encode(swapped)},images)
rejection("orphanAfterCompleted",ctx,marker,rows,{**images,"other":b"XISF0100other"})
print(json.dumps({"schema":"BKL046-BN-artifact-binder-selftest-v1","fixtureSha256":sha256(args.fixture.read_bytes()).hexdigest(),
                  "fullCaseRecords":full["completedCaseRecords"],"partialCaseRecords":partial["completedCaseRecords"],
                  "classification":full["classification"],"partialOrphanImageClassified":True,
                  "rejected":errors,"nativeCalls":0,"admissionRequested":False,"scientificClosures":0},
                 indent=2,sort_keys=True,allow_nan=False))
