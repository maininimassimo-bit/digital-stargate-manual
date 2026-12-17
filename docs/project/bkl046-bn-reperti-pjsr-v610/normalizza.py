"""Bind raw PJSR capture bytes to the process identity observed by the parent."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from types import ModuleType

BINDER = "aba06ad6ae7b458f044f038a51909d0fc420907166d228a23d98f49a68d4c769"
CLASSIFIER = "f455520f5b92d5576a2a11fef5ce8a2dc64f261d9d8dcf1da3bb27440ba1d9cf"
MATRIX = "eddda02d9a071707cc9da028b7fb3c52101e1c5587da615b98d69019cea10144"
SEALER = "89940308ea713a57dcf6d8d8a8031c9afb6e610ce54c5d3eb310524e581995ee"
CONSOLE_PREFIX = "DSG_BKL046_BN_TERMINAL_V1 "

def load(path, pin, name):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"{name.upper()}_PIN_MISMATCH")
    module = ModuleType(name)
    exec(compile(raw,name,"exec"),module.__dict__)
    return module

def demand(test, label):
    if not test:
        raise ValueError(label)

def bridge(binder, decode, matrix, kind, expected, raw):
    """The expected child identity and console bytes come from the parent observer."""
    required = {"bindingSha256","sourceSha256","parent","child"}
    demand(set(expected)==required and kind in ("fixture","observed-candidate"),"AUTHORITY_SCOPE_INVALID")
    parent, child = (binder.identity(expected[key]) for key in ("parent","child"))
    read = binder.read
    binding_bytes = read(raw/"admission-binding.json",8<<10)
    source_bytes = read(raw/"capture-entry.js",128<<10)
    demand(binder.digest(binding_bytes)==expected["bindingSha256"]
           and binder.digest(source_bytes)==expected["sourceSha256"],"PJSR_BOUND_INPUT_CHANGED")
    binding = decode(binding_bytes)
    demand(binding["schema"]=="BKL046-BN-PJSR-binding-v1" and binding["milestone"]=="BKL-046"
           and parent=={key:binding[key] for key in parent},"PJSR_PARENT_MISMATCH")
    demand(not (raw/"capture-failure.json").exists(), "PJSR_FAILURE_DIAGNOSTIC_PRESENT")
    record = {key:binding[key] for key in ("operation","reservation","requestSha256","nonce")}
    record.update(bindingSha256=expected["bindingSha256"],sourceSha256=expected["sourceSha256"],
                  matrixSha256=MATRIX,build=matrix["targetBuildToVerifyAtRuntime"])
    start_raw = read(raw/"capture-start.json",8<<10)
    finish_raw = read(raw/"capture-finish.json",16<<10)
    demand(decode(start_raw)=={"schema":"BKL046-BN-PJSR-start-v1",**record},"PJSR_START_MISMATCH")
    ids = [row["id"] for row in matrix["cases"]]
    finish = decode(finish_raw)
    failures = finish.get("processFailures")
    demand(type(failures) is int and 0<=failures<=len(ids)
           and finish=={"schema":"BKL046-BN-PJSR-finish-v1",**record,"caseIds":ids,"processFailures":failures},
           "PJSR_FINISH_MISMATCH")
    console = read(raw/"console.txt",64<<10)
    signals = [line for line in console.decode("utf-8").splitlines() if line.startswith(CONSOLE_PREFIX)]
    signal = CONSOLE_PREFIX + " ".join((record["operation"],record["reservation"],
                                    expected["sourceSha256"],binder.digest(finish_raw)))
    demand(signals==[signal],"PJSR_TERMINAL_MISMATCH")
    context = binder.binding({"schema":"BKL046-BN-binding-candidate-v1","kind":kind,
        "milestone":"BKL-046",**{key:record[key] for key in ("operation","reservation","requestSha256")},
        "matrixSha256":MATRIX,"captureCodeSha256":binder.CAPTURE_PIN,
        "originalParent":parent,"pixinsight":child})
    marker = {key:context[key] for key in ("operation","reservation","pixinsight","kind")}
    marker.update(bindingSha256=binder.digest(binder.encode(context)),reportedBuild=record["build"])
    folder = raw/"capture"
    rows, images = {}, {}
    for cid in ids:
        case = decode(read(folder/(cid+".json"),64<<10))
        demand(case["id"]==cid and type(case["processReturned"]) is bool,"PJSR_CASE_MISMATCH")
        image_hash = None
        if case["processReturned"]:
            images[cid] = read(folder/(cid+".xisf"),8<<20)
            image_hash = binder.digest(images[cid])
        rows[cid]=binder.encode({"bindingSha256":marker["bindingSha256"],"pixinsight":child,
                                "imageSha256":image_hash,"case":case})
    expected_files = {cid+".json" for cid in ids} | {cid+".xisf" for cid in images}
    demand({p.name for p in folder.iterdir()}==expected_files and len(ids)-len(images)==failures,
           "PJSR_RAW_INVENTORY_MISMATCH")
    return context, marker, rows, images, {"console":binder.digest(console),
        "start":binder.digest(start_raw),"finish":binder.digest(finish_raw)}

def main(archive_root, raw_path, authority, output):
    root, raw, authority, out = map(Path,(archive_root,raw_path,authority,output))
    binder = load(root/"BKL046-BN-custodia-candidata-v595/riconcilia.py",BINDER,"binder")
    classifier = load(root/"BKL046-BN-verifica-campioni-v593/verifica.py",CLASSIFIER,"classifier")
    sealer = load(root/"BKL046-BN-XISF-R4-v607/sigilla.py",SEALER,"sealer")
    matrix_path = root/"BKL046-BN-passaggio-build-v592/matrice-prova.json"
    matrix_bytes = binder.read(matrix_path,128<<10)
    demand(binder.digest(matrix_bytes)==MATRIX,"FROZEN_MATRIX_CHANGED")
    matrix = classifier.decode(matrix_bytes)
    scope = classifier.decode(binder.read(authority,8<<10))
    ctx, marker, rows, images, raw_pins = bridge(binder,classifier.decode,matrix,"fixture",scope,raw)
    out.mkdir()
    for cid,item in rows.items():
        (out/(cid+".json")).write_bytes(item)
    for cid,item in images.items():
        (out/(cid+".xisf")).write_bytes(item)
    (out/"marker.json").write_bytes(binder.encode(marker))
    verifier = sealer.module("bn_xisf",sealer.pinned(root,"xisf","BKL046-BN-XISF-v606/verifica-xisf.py"))
    runtime = verifier.load_runtime(root/"BKL046-BN-XISF-v606"/"runtime")
    seal = sealer.seal(binder,classifier.__dict__,matrix,ctx,out,verifier,runtime)
    demand(seal["completedCaseRecords"]==24 and seal["verifiedXisfCount"]==24,"FIXTURE_COVERAGE_DIFFERENT")
    print(json.dumps({"schema":"BKL046-BN-PJSR-to-dossier-v610","kind":"fixture",
                      "verifiedCases":seal["completedCaseRecords"],"verifiedXisf":seal["verifiedXisfCount"],
                      "bindingSha256":seal["bindingSha256"],"classification":seal["classification"],
                      "rawSha256":raw_pins,"nativeAdmissionVerified":False,"pixInsightStarted":False},indent=2))

if __name__ == "__main__":
    main(*sys.argv[1:])
