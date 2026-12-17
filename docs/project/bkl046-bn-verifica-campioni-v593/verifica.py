"""Classify captured BackgroundNeutralization samples against the v592 matrix."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from statistics import median
import struct

MATRIX_PIN = "eddda02d9a071707cc9da028b7fb3c52101e1c5587da615b98d69019cea10144"
PIXELS_PER_CHANNEL = 64
SCHEMA = "BKL046-BN-captured-pixels-v1"


def f32(n):
    return struct.unpack("<f",struct.pack("<f",n))[0]


def require(condition,message):
    if not condition:
        raise ValueError(message)


def decode(raw):
    def pairs(items):
        data = dict(items)
        require(len(data)==len(items),"JSON duplicate member")
        return data

    def invalid_constant(_):
        raise ValueError("Invalid JSON numeric constant")

    require(len(raw)<=4<<20,"Oversize JSON capture")
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid_constant)


def numbers(values,bits,channels):
    require(isinstance(values,list) and len(values)==channels,"Unexpected channel count")
    for row in values:
        require(isinstance(row,list) and len(row)==PIXELS_PER_CHANNEL,"Unexpected channel shape")
        require(all(type(v) in (float,int) and isfinite(v) and 0<=v<=1 for v in row),
                "Invalid normalized pixel")
        if bits==32:
            require(all(f32(v)==v for v in row),"Pixel is not exactly representable in binary32")
    return values


def const_planes(constants):
    return [[v]*PIXELS_PER_CHANNEL for v in constants]


def classify(matrix,capture):
    require(capture.get("schema")==SCHEMA and capture.get("matrixSha256")==MATRIX_PIN,"Capture matrix differs")
    require(capture.get("kind") in ("fixture","observed-candidate"),"Unknown capture kind")
    require(capture.get("reportedBuild")==matrix["targetBuildToVerifyAtRuntime"],"Reported build differs")
    expected = matrix["cases"]
    rows = capture.get("rows")
    require(isinstance(rows,list) and len(rows)==len(expected),"Missing or extra case")
    target_candidates = (matrix["targetBackground"],f32(matrix["targetBackground"]))
    tolerance = matrix["comparePerChannelTolerance"]
    result = []
    for case,row in zip(expected,rows,strict=True):
        cid = case["id"]
        require(row.get("id")==cid,"Missing, reordered or duplicate case")
        bits = case["targetBits"]
        require(row.get("targetBits")==bits and row.get("referenceBits")==case["referenceBits"],"Sample format differs")
        params = row["paramsAfterSet"]
        require(params["mode"]==matrix["mode"] and params["useROI"] is False
                and params["separateReferenceView"] is True and params["limits"]==case["limits"]
                and all(type(v) in (float,int) for v in params["limits"])
                and type(params["targetBackground"]) in (int,float) and params["targetBackground"] in target_candidates,
                "Parameter readback differs")
        base = numbers(row["targetBefore"],bits,3)
        refs = numbers(row["referenceBefore"],case["referenceBits"],len(case["referenceConstant"]))
        require(base==const_planes(case["targetConstantRgb"]) and refs==const_planes(case["referenceConstant"]),
                "Fixture pixel readback differs")
        discriminator = case["strictBoundsPrediction"]!=case["documentedInclusiveUpperPrediction"]
        success = row.get("processReturned")
        require(type(success)==bool,"Missing return value")
        if not success:
            require("targetAfter" not in row and "reopenedTarget" not in row and isinstance(row.get("errorClass"),str)
                    and bool(row["errorClass"]),"Process failure payload conflicts with measurement")
            result.append({"id":cid,"classification":"PROCESS_FAILURE","distinguishesModels":discriminator,
                           "errorClass":row["errorClass"]})
            continue
        after = numbers(row["targetAfter"],bits,3)
        reopened = numbers(row["reopenedTarget"],bits,3)
        require(reopened==after,"Saved pixel reread differs")
        if any(v in (0,1) for channel in after for v in channel):
            result.append({"id":cid,"classification":"CLIPPING_OR_ENDPOINT",
                           "distinguishesModels":discriminator})
            continue
        offsets = [[b-a+params["targetBackground"] for b,a in zip(bp,ap,strict=True)]
                   for bp,ap in zip(base,after,strict=True)]

        def agreements(key):
            prediction = case[key]
            if len(prediction)==1:
                prediction = prediction*3
            return all(abs(v-p)<=tolerance for channel,p in zip(offsets,prediction,strict=True) for v in channel)

        strict = agreements("strictBoundsPrediction")
        inclusive = agreements("documentedInclusiveUpperPrediction")
        status = {(True,True):"BOTH",(True,False):"STRICT_ONLY",
                  (False,True):"INCLUSIVE_ONLY",(False,False):"NEITHER"}[strict,inclusive]
        result.append({"id":cid,"classification":status,"distinguishesModels":discriminator,
                       "medianImpliedBackground":[median(c) for c in offsets],
                       "channelSpread":[max(c)-min(c) for c in offsets]})
    counted = {"strictOnly":0,"inclusiveOnly":0,"both":0,"neither":0,"clipped":0,"failed":0}
    keys = {"STRICT_ONLY":"strictOnly","INCLUSIVE_ONLY":"inclusiveOnly","BOTH":"both",
            "NEITHER":"neither","CLIPPING_OR_ENDPOINT":"clipped","PROCESS_FAILURE":"failed"}
    for row in result:
        counted[keys[row["classification"]]] += 1
    return {"schema":"BKL046-BN-pixel-classification-v1","matrixSha256":MATRIX_PIN,
            "captureKind":capture["kind"],"authenticityOrR4AdmissionVerifiedByThisTool":False,
            "counts":counted,"cases":result}


def fixture(matrix,prediction):
    rows = []
    for case in matrix["cases"]:
        t = f32(matrix["targetBackground"])
        offsets = case[prediction]
        if len(offsets)==1:
            offsets = offsets*3
        convert = f32 if case["targetBits"]==32 else float
        after = const_planes([convert(0.625+t-o) for o in offsets])
        rows.append({"id":case["id"],"targetBits":case["targetBits"],"referenceBits":case["referenceBits"],
                     "paramsAfterSet":{"mode":matrix["mode"],"useROI":False,"separateReferenceView":True,
                                       "limits":case["limits"],"targetBackground":t},
                     "targetBefore":const_planes(case["targetConstantRgb"]),
                     "referenceBefore":const_planes(case["referenceConstant"]),
                     "processReturned":True,"targetAfter":after,"reopenedTarget":deepcopy(after)})
    return {"schema":SCHEMA,"kind":"fixture","matrixSha256":MATRIX_PIN,
            "reportedBuild":matrix["targetBuildToVerifyAtRuntime"],"rows":rows}


def run_selftest(matrix):
    strict = fixture(matrix,"strictBoundsPrediction")
    include = fixture(matrix,"documentedInclusiveUpperPrediction")
    n = matrix["discriminatingCases"]
    a,b = (classify(matrix,f)["counts"] for f in (strict,include))
    require((a["strictOnly"],a["both"],b["inclusiveOnly"],b["both"])==(n,len(matrix["cases"])-n,n,len(matrix["cases"])-n),
            "Fixture discrimination mismatch")
    rejected = {}

    def detect(name,modify):
        candidate = deepcopy(strict)
        modify(candidate)
        try:
            classify(matrix,candidate)
        except ValueError as error:
            rejected[name] = str(error)
        else:
            raise ValueError(f"Undetected capture defect: {name}")

    detect("missing",lambda x:x["rows"].pop())
    detect("duplicate",lambda x:x["rows"].__setitem__(1,x["rows"][0]))
    detect("wrongBuild",lambda x:x.__setitem__("reportedBuild",1706))
    detect("wrongPin",lambda x:x.__setitem__("matrixSha256","0"*64))
    detect("changedParameter",lambda x:x["rows"][0]["paramsAfterSet"].__setitem__("useROI",True))
    detect("changedReference",lambda x:x["rows"][0]["referenceBefore"][0].__setitem__(0,0.5))
    detect("changedSavedPixel",lambda x:x["rows"][0]["reopenedTarget"][0].__setitem__(0,0.5))
    detect("nonFinite",lambda x:x["rows"][0]["targetAfter"][0].__setitem__(0,float("nan")))
    candidate = deepcopy(strict)
    probed = candidate["rows"][0]
    probed["processReturned"] = False
    probed["errorClass"] = "MOCK_RETURNED_FALSE"
    del probed["targetAfter"],probed["reopenedTarget"]
    require(classify(matrix,candidate)["counts"]["failed"]==1,"Process failure lost")
    candidate = deepcopy(strict)
    for i,level in ((0,0.21875),(1,0)):
        candidate["rows"][i]["targetAfter"] = const_planes([level]*3)
        candidate["rows"][i]["reopenedTarget"] = const_planes([level]*3)
    anomalous = classify(matrix,candidate)["counts"]
    require(anomalous["neither"]==1 and anomalous["clipped"]==1,"Unexpected observations lost")
    return {"schema":"BKL046-BN-pixel-classification-selftest-v1","matrixSha256":MATRIX_PIN,
            "strictFixture":a,"inclusiveFixture":b,"rejected":rejected,
            "failureAndOutlierCasesPreserved":True,"nativeCalls":0,"scientificClosures":0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix",type=Path,required=True)
    parser.add_argument("--capture",type=Path)
    args = parser.parse_args()
    raw = args.matrix.read_bytes()
    require(sha256(raw).hexdigest()==MATRIX_PIN,"Frozen matrix differs")
    matrix = decode(raw)
    result = classify(matrix,decode(args.capture.read_bytes())) if args.capture else run_selftest(matrix)
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))


if __name__ == "__main__":
    main()
