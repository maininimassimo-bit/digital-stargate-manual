"""Numerically classify fixed-grid CFA results. The caller verifies process custody separately."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
import zipfile

FIXTURE="47581e2337bd18aa047e7bd95bfb796f98da930a770d426ee5e16cf005a90728"
PREDICTIONS="6c6b3b0efb09bd6689c0e18faab410ab1c6b60ece143e68f75b7c11ab0030a90"
PAYLOAD="39b7f163edda34ccfa0ecb8e49282a8e26e7422101e181ee19086068791d72c8"
TOLERANCE=1e-6
GUARD=1e-7
CONFIG=("Square","Variable15/direct","Variable15/LUT")

def require(condition,error):
    if not condition:
        raise ValueError(error)

def oracle(path):
    require(sha256(path.read_bytes()).hexdigest()==PREDICTIONS,"ORACLE_ARCHIVE")
    with zipfile.ZipFile(path) as z:
        require(z.namelist()==["predictions.json"],"ORACLE_MEMBERS")
        payload=z.read("predictions.json")
    require(sha256(payload).hexdigest()==PAYLOAD,"ORACLE_PAYLOAD")
    return json.loads(payload)

def finite(value):
    return type(value) in (float,int) and math.isfinite(value)

def ingest(receipt,ref):
    require(receipt.get("schema")=="BKL046_CFA_SAMPLED_OUTPUTS_V1","SCHEMA")
    require(receipt.get("fixtureSha256")==FIXTURE and receipt.get("predictionPayloadSha256")==PAYLOAD,
            "INPUT_BINDING")
    require(receipt.get("coordinates")==ref["coordinates"],"COORDINATES")
    expected={(case,method) for case in ref["predictions"] for method in CONFIG}
    rows={}
    for entry in receipt.get("cases",[]):
        key=(entry["case"],entry["configuration"])
        require(key in expected and key not in rows,"UNKNOWN_OR_DUPLICATE_CASE")
        require(entry.get("state")=="OBSERVED","FAILED_OR_UNOBSERVED_CASE")
        samples=entry["samples"]
        require(len(samples)==len(ref["coordinates"]),"PIXELS")
        for pixel in samples:
            require(len(pixel)==3,"CHANNELS")
            for pair in pixel:
                require(len(pair)==2 and finite(pair[0]) and pair[0]>=0,"WEIGHT")
                require((pair[0]>GUARD and finite(pair[1])) or
                        (pair[0]<=GUARD and pair[1] is None),"SAMPLE")
        rows[key]=samples
    require(set(rows)==expected,"INCOMPLETE_CASES")
    return rows

def compare(a,b):
    common=0
    mismatches=0
    peak=0.0
    for pa,pb in zip(a,b,strict=True):
        for (wa,xa),(wb,xb) in zip(pa,pb,strict=True):
            sa,sb=wa>GUARD,wb>GUARD
            mismatches+=sa!=sb
            if sa and sb:
                common+=1
                peak=max(peak,abs(xa-xb))
    return dict(commonSamples=common,supportMismatches=mismatches,maxAbsOnCommon=peak)

def square_fit(rows,ref):
    allowed=None
    per_case={}
    for key,hypotheses in ref["predictions"].items():
        observed=rows[key,"Square"]
        fits={hypothesis:compare(observed,data) for hypothesis,data in hypotheses.items()}
        accepted={h for h,r in fits.items() if r["commonSamples"]>0 and
                  r["supportMismatches"]==0 and r["maxAbsOnCommon"]<=TOLERANCE}
        require(accepted,"SQUARE_CASE_DOES_NOT_MATCH")
        allowed=accepted if allowed is None else allowed&accepted
        per_case[key]=fits
    require(allowed,"INCONSISTENT_SQUARE_CONVENTION")
    require(len(allowed)==1,"AMBIGUOUS_SQUARE_CONVENTION")
    return next(iter(allowed)),per_case

def variable_controls(rows,ref):
    checks=[]
    for key in ref["predictions"]:
        for target in CONFIG[1:]:
            a=rows[key,target]
            cmp=compare(a,rows[key,"Square"])
            item=dict(case=key,configuration=target,vsSquare=cmp)
            if key.split("/")[1]=="flat":
                errors=[abs(v-(.125,.25,.375)[c]) for pixel in a
                        for c,(w,v) in enumerate(pixel) if w>GUARD]
                require(errors and max(errors)<=TOLERANCE,"VARIABLE_FLAT")
                item["flatMaxAbs"]=max(errors)
            if key.split("/")[1]=="blueImpulse":
                baseline=rows[key.replace("/blueImpulse/","/flat/"),target]
                peaks=[0.,0.,0.]
                counts=[0,0,0]
                for px,p0 in zip(a,baseline,strict=True):
                    for c,((wa,va),(wb,vb)) in enumerate(zip(px,p0,strict=True)):
                        require((wa>GUARD)==(wb>GUARD),"IMPULSE_SUPPORT_CHANGED")
                        if wa>GUARD:
                            counts[c]+=1
                            peaks[c]=max(peaks[c],abs(va-vb))
                require(all(counts) and max(peaks[:2])<=TOLERANCE and peaks[2]>TOLERANCE,
                        "BLUE_IMPULSE")
                item["impulseMaxAbsByChannel"]=peaks
            checks.append(item)
    return checks

def evaluate(receipt,ref):
    rows=ingest(receipt,ref)
    selected,case_fits=square_fit(rows,ref)
    contrasts={key:compare(rows[key,CONFIG[1]],rows[key,CONFIG[2]]) for key in ref["predictions"]}
    checks=variable_controls(rows,ref)
    return dict(schema="BKL046_CFA_SAMPLED_OUTPUTS_ANALYSIS_V1",squareConvention=selected,
                squareCases=len(case_fits),squareDetails=case_fits,variableCases=len(checks),
                controls=checks,variableDirectVsLut=contrasts,scientificQualification=False,
                coordinatorCustodyVerified=False,nativeExecutionAttested=False)

def synthetic(ref):
    cases=[]
    for key,hypotheses in ref["predictions"].items():
        for method in CONFIG:
            cases.append(dict(case=key,configuration=method,state="OBSERVED",
                              samples=hypotheses["stored:1/2"]))
    return dict(schema="BKL046_CFA_SAMPLED_OUTPUTS_V1",cases=cases,coordinates=ref["coordinates"],
                fixtureSha256=FIXTURE,predictionPayloadSha256=PAYLOAD)

def selftest(ref):
    fixture=synthetic(ref)
    assert evaluate(fixture,ref)["squareConvention"]=="stored:1/2"
    cases={}
    def reject(expected,change):
        test=deepcopy(fixture)
        change(test)
        try:
            evaluate(test,ref)
        except ValueError as exc:
            assert str(exc)==expected,(str(exc),expected)
            cases[expected]=True
        else:
            raise AssertionError(expected)

    def inconsistent(test):
        entry=next(row for row in test["cases"] if row["configuration"]=="Square" and
                   row["case"].endswith("/spatialGradient/projective"))
        entry["samples"]=ref["predictions"][entry["case"]]["inverse:0"]

    def alter_square(test,weight=False):
        first=test["cases"][0]
        for pixel in first["samples"]:
            for index,(w,v) in enumerate(pixel):
                if w>GUARD:
                    pixel[index]=[0.,None] if weight else [w,v+.01]
                    return
        raise AssertionError("missing target")

    def crosstalk(test):
        case=next(row for row in test["cases"] if row["configuration"]==CONFIG[1] and
                  "/blueImpulse/" in row["case"])
        target=next(pixel[0] for pixel in case["samples"] if pixel[0][0]>GUARD)
        # Isolate shared fixture arrays so only this single observed case changes.
        case["samples"]=[[pair.copy() for pair in pixel] for pixel in case["samples"]]
        for pixel in case["samples"]:
            if pixel[0][0]>GUARD:
                pixel[0][1]=target[1]+.01
                return

    def square_change(test,weight=False):
        test["cases"][0]["samples"]=deepcopy(test["cases"][0]["samples"])
        alter_square(test,weight)

    reject("INCOMPLETE_CASES",lambda r:r["cases"].pop())
    reject("UNKNOWN_OR_DUPLICATE_CASE",lambda r:r["cases"].append(r["cases"][0]))
    reject("FAILED_OR_UNOBSERVED_CASE",lambda r:r["cases"][0].update(state="FAILED"))
    reject("INPUT_BINDING",lambda r:r.update(fixtureSha256="0"*64))
    reject("INCONSISTENT_SQUARE_CONVENTION",inconsistent)
    reject("SQUARE_CASE_DOES_NOT_MATCH",square_change)
    reject("BLUE_IMPULSE",crosstalk)
    weight_case=deepcopy(fixture)
    square_change(weight_case,True)
    try:
        evaluate(weight_case,ref)
    except ValueError as exc:
        assert str(exc)=="SQUARE_CASE_DOES_NOT_MATCH"
        cases["SQUARE_SUPPORT_CHANGE"]=True
    else:
        raise AssertionError("SQUARE_SUPPORT_CHANGE")
    return dict(schema="BKL046_CFA_SAMPLED_OUTPUTS_SELFTEST_V1",syntheticAccepted=72,
                negativeControls=cases,nativeExecutions=0)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("oracle",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--receipt",type=Path)
    options=parser.parse_args()
    ref=oracle(options.oracle)
    result=selftest(ref) if options.receipt is None else evaluate(json.loads(options.receipt.read_bytes()),ref)
    with options.output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")

if __name__=="__main__":
    main()
