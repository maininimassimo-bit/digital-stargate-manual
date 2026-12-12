"""Compare eight captured Orion outputs with the frozen offline oracle."""
import argparse
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from math import fsum
from pathlib import Path
import runpy
from zipfile import ZipFile

HERE=Path(__file__).parent
SHARED=HERE.parent/"BKL046-N11B-Drizzle-valutatore-PixInsight-20261204/valuta.py"
SHARED_SHA="64512e6c5c193b375e9d6fc65b93156fdcba7fe4280cbf772cce2f019cb6d9fa"
ZIP_SHA="11550f877e2de5342e92c831d730441f86ed3e430d2c32de2516902b33986ea8"
ORACLE_SHA="3af4b75c90edd5eb105a0b298714112e3d70f65449bf589e29a1a3619d82dfb0"
SCHEMA="BKL046_ORION_F658N_DRIZZLE_CAPTURE_V1"


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok,message):
    if not ok:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def setup():
    need(digest(SHARED.read_bytes())==SHARED_SHA,"PINNED_CAPTURE_VALIDATOR")
    shared=runpy.run_path(str(SHARED))
    path=HERE/"oracolo.zip"
    raw=path.read_bytes()
    need(digest(raw)==ZIP_SHA,"ORACLE_ARCHIVE")
    with ZipFile(BytesIO(raw)) as z:
        need(z.namelist()==["oracolo.json"],"ORACLE_ROSTER")
        oracle_raw=z.read("oracolo.json")
    need(digest(oracle_raw)==ORACLE_SHA,"ORACLE_JSON")
    return shared,shared["decode"](oracle_raw)


def identify(ref):
    return (ref["inputArchiveSha256"],ref["inputPlanSha256"],ORACLE_SHA)


def evaluate(raw,shared,ref,mode,cap_pin,witness_pin):
    need(type(raw) is bytes and 0<len(raw)<=1_000_000,"CAPTURE_BYTES")
    need(isinstance(cap_pin,str) and digest(raw)==cap_pin,"CAPTURE_AUTHENTICATED_PIN")
    need(isinstance(witness_pin,str) and shared["HEX"].fullmatch(witness_pin),"WITNESS_AUTHENTICATED_PIN")
    fields=shared["exact_fields"]
    bounded=shared["bounded_vector"]
    packet=shared["decode"](raw)
    fields(packet,"schema mode build inputArchiveSha256 inputPlanSha256 oracleSha256 witnessSha256 rejectionAddressing logicalGrid observations","CAPTURE_FIELDS")
    need(packet["schema"]==SCHEMA and mode in ("REPLICA","NATIVE_CAPTURE")
         and packet["mode"]==mode and type(packet["build"]) is int and packet["build"]==1719
         and tuple(packet[key] for key in ("inputArchiveSha256","inputPlanSha256","oracleSha256"))==identify(ref),
         "CAPTURE_SCOPE")
    need(packet["witnessSha256"]==witness_pin and packet["rejectionAddressing"]=="detector","CAPTURE_WITNESS")
    grid=packet["logicalGrid"]
    fields(grid,"width height center","CAPTURE_GRID")
    need(grid==ref["logicalGrid"] and type(grid["width"]) is int and type(grid["height"]) is int
         and type(grid["center"]) is list and all(type(v) is int for v in grid["center"]),"CAPTURE_GRID")
    rows={}
    need(type(packet["observations"]) is list and len(packet["observations"])==8,"CAPTURE_ARM_COUNT")
    for row in packet["observations"]:
        fields(row,"phase mode label sidecarSha256 sourceSha256 pixels values weights","CAPTURE_ARM_FIELDS")
        need(type(row["phase"]) in (int,float) and row["phase"] in (0.,.5) and
             row["mode"] in ("fixed","registered") and row["label"] in ("quiet","dq-probe"),"CAPTURE_ARM")
        key=(row["phase"],row["mode"],row["label"])
        need(key not in rows,"CAPTURE_DUPLICATE_ARM")
        rows[key]=row

    norm=ref["normalization"]
    result=[]
    maximum=0.
    for case in ref["cases"]:
        by_arm={}
        for arm in case["arms"]:
            key=case["phase"],arm["mode"],arm["label"]
            need(key in rows,"CAPTURE_MISSING_ARM")
            row=rows.pop(key)
            need(row["sidecarSha256"]==arm["sidecarSha256"] and row["sourceSha256"]==arm["sourceSha256"],
                 "CAPTURE_INPUT_BINDING")
            need(row["pixels"]==arm["pixels"] and all(type(v) is int for pix in row["pixels"] for v in pix),
                 "CAPTURE_PIXELS")
            px=len(arm["pixels"])
            values=bounded(row["values"],px)
            weights=bounded(row["weights"],px,True)
            sentinel=arm["pixels"].index(arm["sentinel"])
            deviation=abs(values[sentinel]-arm["values"][sentinel])
            need(deviation<=shared["SAMPLE_TOL"],"CAPTURE_DQ_SENTINEL")
            maximum=max(maximum,deviation)
            need(max(abs(a-b) for a,b in zip(values,arm["values"],strict=True))<=shared["SAMPLE_TOL"],
                 "CAPTURE_SAMPLES")
            need(max(abs(a-b) for a,b in zip(weights,arm["weights"],strict=True))<=shared["NORMALIZED_WEIGHT_TOL"],
                 "CAPTURE_WEIGHTS")
            rate=fsum((v-norm["pedestal"])*norm["ratePerUnit"]*area/norm["nominalArea"]
                      for v,area in zip(values,arm["area"],strict=True))
            by_arm[(arm["mode"],arm["label"])]=(values,weights,rate)
        for placement in ("fixed","registered"):
            a,aw,_=by_arm[placement,"quiet"]
            b,bw,_=by_arm[placement,"dq-probe"]
            for left,right in ((a,b),(aw,bw)):
                need(max(abs(x-y) for x,y in zip(left,right,strict=True))<=shared["QUIET_PROBE_TOL"],
                     "CAPTURE_PROBE_LEAK")
        contrast=100*(by_arm["registered","quiet"][2]-by_arm["fixed","quiet"][2])/norm["detectorRate"]
        need(abs(contrast-case["contrastPp"])<=shared["CONTRAST_TOL_PP"],"CAPTURE_CONTRAST")
        result.append({"phase":case["phase"],"observedPp":contrast,"referencePp":case["contrastPp"]})
    need(not rows and result[0]["observedPp"]*result[1]["observedPp"]<0,"CAPTURE_REVERSAL")
    return {"schema":"BKL046_ORION_F658N_CAPTURE_COMPARISON_V1","mode":mode,"contrasts":result,
            "dqSentinelsChecked":8,"maxDqSentinelDeviation":maximum,
            "nativeProvenanceEstablishedByThisTool":False,"authorizesR4Action":False,"scientificClosures":0}


def synthetic(ref):
    a,p,o=identify(ref)
    rows=[]
    for case in ref["cases"]:
        for arm in case["arms"]:
            rows.append(dict(phase=case["phase"],**{key:arm[key] for key in
                             ("mode","label","sidecarSha256","sourceSha256","pixels","values","weights")}))
    return deepcopy(dict(schema=SCHEMA,mode="REPLICA",build=1719,inputArchiveSha256=a,inputPlanSha256=p,
                         oracleSha256=o,witnessSha256="a"*64,rejectionAddressing="detector",
                         logicalGrid=ref["logicalGrid"],observations=rows))


def tests(shared,ref):
    good=synthetic(ref)
    raw=encode(good)
    check=evaluate(raw,shared,ref,"REPLICA",digest(raw),"a"*64)
    first=ref["cases"][0]["arms"][1]
    sentinel=first["pixels"].index(first["sentinel"])
    test_cases=(
        ("phase",lambda p:p["observations"][0].update(phase=.5),"CAPTURE_DUPLICATE_ARM"),
        ("grid",lambda p:p["logicalGrid"].update(center=[28,27]),"CAPTURE_GRID"),
        ("witness",lambda p:p.update(witnessSha256="b"*64),"CAPTURE_WITNESS"),
        ("sidecar",lambda p:p["observations"][0].update(sidecarSha256="0"*64),"CAPTURE_INPUT_BINDING"),
        ("unmasked",lambda p:p["observations"][1]["values"].__setitem__(sentinel,first["sentinelUnmaskedSample"]),"CAPTURE_DQ_SENTINEL"),
        ("weight",lambda p:p["observations"][0]["weights"].__setitem__(0,0.),"CAPTURE_MISSING_WEIGHT"),
        ("missing",lambda p:p["observations"].pop(),"CAPTURE_ARM_COUNT"),
    )
    rejections={}
    for name,change,reason in test_cases:
        packet=deepcopy(good)
        change(packet)
        payload=encode(packet)
        try:
            evaluate(payload,shared,ref,"REPLICA",digest(payload),"a"*64)
        except ValueError as exc:
            need(str(exc)==reason,"UNEXPECTED:"+str(exc))
            rejections[name]=reason
        else:
            raise ValueError("ACCEPTED_INVALID:"+name)
    try:
        evaluate(raw,shared,ref,"NATIVE_CAPTURE",digest(raw),"a"*64)
    except ValueError as exc:
        need(str(exc)=="CAPTURE_SCOPE","REPLICA_REFUSAL")
        rejections["replicaAsNative"]=str(exc)
    else:
        raise ValueError("REPLICA_AS_NATIVE")
    return {"schema":"BKL046_ORION_F658N_CAPTURE_EVALUATOR_TEST_V1","synthetic":check,"rejections":rejections}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--capture",type=Path)
    parser.add_argument("--capture-sha256")
    parser.add_argument("--witness-sha256")
    args=parser.parse_args()
    shared,ref=setup()
    if args.capture:
        result=evaluate(args.capture.read_bytes(),shared,ref,"NATIVE_CAPTURE",
                        args.capture_sha256,args.witness_sha256)
    else:
        result=tests(shared,ref)
    with args.out.open("xb") as file:
        file.write(encode(result))
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
