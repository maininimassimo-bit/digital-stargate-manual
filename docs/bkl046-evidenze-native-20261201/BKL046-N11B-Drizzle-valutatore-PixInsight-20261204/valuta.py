"""Compare retained PixInsight output samples with the offline reference."""
from copy import deepcopy
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re
import sys
import zipfile

HERE=Path(__file__).parent
ORACLE_ZIP="5a1112ccafe3a0203582112216be64fefad7b0e2f2878419b850ea6d51b70c00"
ORACLE_JSON="b8d16aa37604b5df8e1b679f9da80b519f62d0d28edb210965ca2260f0e54690"
INPUTS="38927ba9095fc6787806bfea3a01e0bc6a3d834ff8ad1b7ba50f161e8191039c"
PLAN="526780857f57a2593fa44ca4a11d6f92482f25a3b45c8fc01c3a4618280bbc92"
HEX=re.compile(r"[a-f0-9]{64}")
SAMPLE_TOL=5e-5
NORMALIZED_WEIGHT_TOL=5e-5
QUIET_PROBE_TOL=5e-7
CONTRAST_TOL_PP=.03


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def unique(items):
    result={}
    for key,value in items:
        need(key not in result,"DUPLICATE_JSON_FIELD")
        result[key]=value
    return result


def nonfinite(value):
    raise ValueError(f"NONFINITE_JSON:{value}")


def decode(raw):
    return json.loads(raw,object_pairs_hook=unique,parse_constant=nonfinite)


def load_reference():
    archive=(HERE/"oracolo.zip").read_bytes()
    need(digest(archive)==ORACLE_ZIP,"ORACLE_ARCHIVE")
    with zipfile.ZipFile(io.BytesIO(archive)) as package:
        need(package.namelist()==["oracolo.json"],"ORACLE_MEMBERS")
        raw=package.read("oracolo.json")
    need(digest(raw)==ORACLE_JSON,"ORACLE_JSON")
    return decode(raw)


def exact_fields(row,fields,message):
    need(type(row) is dict and set(row)==set(fields.split()),message)


def bounded_vector(items,size,weights=False):
    need(type(items) is list and len(items)==size,"CAPTURE_VECTOR_SIZE")
    limits=(0,1e12) if weights else (0,1)
    need(all(type(v) in (float,int) and limits[0]<=v<=limits[1] and math.isfinite(v) for v in items),
         "CAPTURE_VECTOR_RANGE")
    if weights:
        need(min(items)>0,"CAPTURE_MISSING_WEIGHT")
        scale=max(items)
        return [v/scale for v in items]
    return items


def compare_packet(raw, trusted_capture_pin, trusted_witness_pin, ref, mode):
    need(type(trusted_capture_pin) is str and HEX.fullmatch(trusted_capture_pin)
         and digest(raw)==trusted_capture_pin,"CAPTURE_AUTHENTICATED_PIN")
    need(type(trusted_witness_pin) is str and HEX.fullmatch(trusted_witness_pin),"WITNESS_AUTHENTICATED_PIN")
    need(type(raw) is bytes and 0<len(raw)<=4_000_000,"CAPTURE_BYTES")
    packet=decode(raw)
    exact_fields(packet,"schema captureMode build archiveSha256 planSha256 oracleSha256 witnessSha256 rejectionAddressing observations",
                 "CAPTURE_FIELDS")
    need(packet["schema"]=="BKL046_N11B_DRIZZLE_CAPTURE_V1" and packet["captureMode"]==mode
         and mode in ("REPLICA","NATIVE_CAPTURE")
         and type(packet["build"]) is int and packet["build"]==1719
         and (packet["archiveSha256"],packet["planSha256"],packet["oracleSha256"])==(INPUTS,PLAN,ORACLE_JSON),
         "CAPTURE_SCOPE")
    need(packet["witnessSha256"]==trusted_witness_pin and packet["rejectionAddressing"]=="detector",
         "CAPTURE_WITNESS_SCOPE")
    need(type(packet["observations"]) is list and len(packet["observations"])==32,"CAPTURE_OBSERVATION_COUNT")
    rows={}
    for row in packet["observations"]:
        exact_fields(row,"source phase pixfrac mode label geometry xdrzSha256 sourceSha256 pixels values weights",
                     "CAPTURE_OBSERVATION_FIELDS")
        need(type(row["source"]) is str and type(row["phase"]) in (int,float) and row["phase"] in (0.,.5)
             and type(row["pixfrac"]) in (int,float) and row["pixfrac"] in (.7,1.)
             and row["mode"] in ("reference","registered") and row["label"] in ("quiet","dq-probe"),
             "CAPTURE_OBSERVATION_SCOPE")
        key=(row["source"],row["phase"],row["pixfrac"],row["mode"],row["label"])
        need(key not in rows,"CAPTURE_DUPLICATE_OBSERVATION")
        rows[key]=row

    contrasts=[]
    for case in ref["cases"]:
        by_arm={}
        for expected in case["arms"]:
            key=(case["source"],case["phase"],case["pixfrac"],expected["mode"],expected["label"])
            need(key in rows,"CAPTURE_ARM_MISSING")
            row=rows.pop(key)
            geometry=row["geometry"]
            exact_fields(geometry,"logicalWidth logicalHeight outputCenterPixel","CAPTURE_GRID_FIELDS")
            need(type(geometry["logicalWidth"]) is int and type(geometry["logicalHeight"]) is int and
                 all(type(v) is int for v in geometry["outputCenterPixel"]) and geometry==case["geometry"],
                 "CAPTURE_GRID_GEOMETRY")
            need(row["xdrzSha256"]==expected["xdrzSha256"] and row["sourceSha256"]==expected["sourceSha256"],
                 "CAPTURE_INPUT_BINDING")
            need(type(row["pixels"]) is list and all(type(pair) is list and len(pair)==2 and
                 all(type(v) is int for v in pair) for pair in row["pixels"])
                 and row["pixels"]==expected["pixels"],"CAPTURE_PIXEL_ADDRESSES")
            size=len(expected["pixels"])
            values=bounded_vector(row["values"],size)
            weights=bounded_vector(row["weights"],size,True)
            sample_error=max(abs(a-b) for a,b in zip(values,expected["samples"],strict=True))
            weight_error=max(abs(a-b) for a,b in zip(weights,expected["normalizedWeights"],strict=True))
            need(sample_error<=SAMPLE_TOL,"CAPTURE_SAMPLES_DIFFER")
            need(weight_error<=NORMALIZED_WEIGHT_TOL,"CAPTURE_WEIGHTS_DIFFER")
            norm=case["normalization"]
            rate=math.fsum((v-norm["pedestal"])*norm["ratePerUnit"]*area/norm["nominalArea"]
                           for v,area in zip(values,expected["areasArcsec2"],strict=True))
            by_arm[expected["mode"],expected["label"]]=(values,weights,rate)
        for placement in ("reference","registered"):
            a,aw,_=by_arm[placement,"quiet"]
            b,bw,_=by_arm[placement,"dq-probe"]
            need(max(abs(x-y) for x,y in zip(a,b,strict=True))<=QUIET_PROBE_TOL and
                 max(abs(x-y) for x,y in zip(aw,bw,strict=True))<=QUIET_PROBE_TOL,"CAPTURE_DQ_PROBE_LEAK")
        contrast=100*(by_arm["registered","quiet"][2]-by_arm["reference","quiet"][2])/norm["detectorRate"]
        need(abs(contrast-case["contrastPp"])<=CONTRAST_TOL_PP,"CAPTURE_CONTRAST_DIFFER")
        contrasts.append(dict(source=case["source"],phase=case["phase"],pixfrac=case["pixfrac"],
                              measuredPp=contrast,offlineReferencePp=case["contrastPp"]))
    need(not rows,"CAPTURE_EXTRA_OBSERVATIONS")
    return dict(schema="BKL046_N11B_DRIZZLE_CAPTURE_COMPARISON_V1",mode=mode,contrasts=contrasts,
                numericalAgreementWithOfflineReference=True,establishesNativeProvenance=False,
                authorizesExecutionOrRelease=False,scientificClosures=0)


def mock(ref):
    rows=[]
    for case in ref["cases"]:
        for arm in case["arms"]:
            rows.append({**{k:case[k] for k in ("source","phase","pixfrac","geometry")},
                         **{k:arm[k] for k in ("mode","label","pixels","xdrzSha256","sourceSha256")},
                         "values":list(arm["samples"]),"weights":[w*3 for w in arm["normalizedWeights"]]})
    return dict(schema="BKL046_N11B_DRIZZLE_CAPTURE_V1",captureMode="REPLICA",build=1719,
                archiveSha256=INPUTS,planSha256=PLAN,oracleSha256=ORACLE_JSON,
                witnessSha256="a"*64,rejectionAddressing="detector",observations=rows)


def encode(row):
    return (json.dumps(row,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def tests(ref):
    original=mock(ref)
    raw=encode(original)
    positive=compare_packet(raw,digest(raw),"a"*64,ref,"REPLICA")
    need(len(positive["contrasts"])==8 and not positive["authorizesExecutionOrRelease"],"LAB_POSITIVE")
    rejects={}
    for case,modify in (
        ("wrongBuild",lambda p:p.update(build=1706)),
        ("wrongWitness",lambda p:p.update(witnessSha256="b"*64)),
        ("referenceAddressing",lambda p:p.update(rejectionAddressing="reference")),
        ("phaseChanged",lambda p:p["observations"][0].update(phase=.5)),
        ("gridShift",lambda p:p["observations"][0]["geometry"].update(outputCenterPixel=[28,27])),
        ("wrongPixel",lambda p:p["observations"][0]["pixels"].__setitem__(0,[0,0])),
        ("missingVariant",lambda p:p["observations"].pop()),
        ("duplicateVariant",lambda p:p["observations"].__setitem__(-1,p["observations"][0])),
        ("wrongSidecar",lambda p:p["observations"][0].update(xdrzSha256="0"*64)),
        ("zeroWeight",lambda p:p["observations"][0]["weights"].__setitem__(0,0.)),
        ("alteredWeight",lambda p:p["observations"][0]["weights"].__setitem__(0,.25)),
        ("alteredScience",lambda p:p["observations"][0]["values"].__setitem__(0,.25)),
        ("maskedProbeLeak",lambda p:p["observations"][1]["values"].__setitem__(0,p["observations"][1]["values"][0]+1e-5)),
    ):
        packet=deepcopy(original)
        modify(packet)
        payload=encode(packet)
        try:
            compare_packet(payload,digest(payload),"a"*64,ref,"REPLICA")
        except ValueError as exc:
            rejects[case]=str(exc)
        else:
            raise AssertionError(case)
    for case,context in (("badCapturePin",("b"*64,"a"*64,"REPLICA")),
                         ("replicaAsNative",(digest(raw),"a"*64,"NATIVE_CAPTURE"))):
        try:
            compare_packet(raw,context[0],context[1],ref,context[2])
        except ValueError as exc:
            rejects[case]=str(exc)
        else:
            raise AssertionError(case)
    return dict(casesChecked=8,captureVariants=32,refusals=rejects,syntheticOnly=True,nativeExecutions=0)


def main():
    ref=load_reference()
    if sys.argv[1]=="test" and len(sys.argv)==3:
        output=tests(ref)
    elif sys.argv[1]=="assess" and len(sys.argv)==6:
        packet=Path(sys.argv[3]).read_bytes()
        output=compare_packet(packet,sys.argv[4],sys.argv[5],ref,"NATIVE_CAPTURE")
    else:
        raise ValueError("USAGE: test OUT or assess OUT CAPTURE CAPTURE_PIN WITNESS_PIN")
    with Path(sys.argv[2]).open("xb") as file:
        file.write(encode(output))


if __name__=="__main__":
    main()