from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import zipfile

PIN="262afd3ea4c13defd92e7a32eebc31960a2a466606a9077fa3282b39c6625d80"
BUILD=1719
KINDS=("unmasked","activeBit","reservedBit")


def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("Duplicate observation field")
        result[key]=value
    return result


def decode(raw):
    return json.loads(raw,object_pairs_hook=unique)


def reference(archive):
    if sha256(archive.read_bytes()).hexdigest()!=PIN:
        raise ValueError("Archive differs")
    with zipfile.ZipFile(archive) as z:
        return decode(z.read("riscontro.json"))["syntheticWitness"]


def checked_vector(values,n,positive=False):
    if not isinstance(values,list) or len(values)!=n or any(
        type(v) not in (int,float) or not math.isfinite(v) or positive and v<=0 for v in values
    ):
        raise ValueError("Invalid probe values or weights")
    return values


def compare(observation,expected):
    n=len(expected)
    values=checked_vector(observation["values"],n)
    weights=checked_vector(observation["weights"],n,positive=True)
    unaffected=weights[-1]
    ref_weight=expected[-1]["weight"]
    return all(abs(v-e["value"])<=1e-6 and abs(w/unaffected-e["weight"]/ref_weight)<=1e-6
               for v,w,e in zip(values,weights,expected,strict=True))


def assess(packet,controls):
    if set(packet)!={"schema","build","fixtureSha256","observations"} or \
       packet["schema"]!="BKL046_XDRZ_DQ_NUMERIC_OBSERVATIONS_V1" or \
       type(packet["build"]) is not int or packet["build"]!=BUILD or packet["fixtureSha256"]!=PIN:
        raise ValueError("Wrong receipt schema, build or fixture")
    observations={}
    for row in packet["observations"]:
        if set(row)!={"scale","case","outputPixels","values","weights"}:
            raise ValueError("Unexpected observation fields")
        key=(row["scale"],row["case"])
        if type(row["scale"]) is not int or key in observations:
            raise ValueError("Duplicate or invalid observation")
        observations[key]=row
    if set(observations)!={(s,k) for s in (1,2) for k in KINDS}:
        raise ValueError("Missing or extra witness variant")
    matches=[]
    for control in controls:
        s=control["scale"]
        points=[p["outputPixel"] for p in control["probes"]]
        for kind in KINDS:
            if observations[s,kind]["outputPixels"]!=points:
                raise ValueError("Probe coordinates differ")
        equivalent={m:[p["models"][m] for p in control["probes"]] for m in ("detector","reference","ignored")}
        for kind in ("unmasked","reservedBit"):
            if not compare(observations[s,kind],equivalent["ignored"]):
                raise ValueError(f"{kind} baseline mismatch")
        options=[model for model,expected in equivalent.items() if compare(observations[s,"activeBit"],expected)]
        if len(options)!=1 or options[0]=="ignored":
            raise ValueError("No distinguishable active rejection")
        matches.append(options[0])
    if len(set(matches))!=1:
        raise ValueError("Rejection addressing disagrees across scales")
    return dict(result=matches[0],verifiedScales=[1,2],productionAuthorized=False)


def mock(controls,models):
    observations=[]
    for control,model in zip(controls,models,strict=True):
        s=control["scale"]
        for kind in KINDS:
            key=model if kind=="activeBit" else "ignored"
            samples=[p["models"][key] for p in control["probes"]]
            normalization=(s+1)*(.5 if kind=="activeBit" else 1)
            observations.append(dict(scale=s,case=kind,outputPixels=[p["outputPixel"] for p in control["probes"]],
                                     values=[p["value"] for p in samples],weights=[p["weight"]*normalization for p in samples]))
    return dict(schema="BKL046_XDRZ_DQ_NUMERIC_OBSERVATIONS_V1",build=BUILD,fixtureSha256=PIN,observations=observations)


def self_test(controls):
    detector=mock(controls,["detector","detector"])
    mapped=mock(controls,["reference","reference"])
    for model,case in (("detector",detector),("reference",mapped)):
        assert assess(case,controls)["result"]==model
    reserved=deepcopy(detector)
    reserved["observations"][2]["values"][0]=.25
    missing=deepcopy(detector)
    missing["observations"].pop()
    wrong_point=deepcopy(detector)
    wrong_point["observations"][0]["outputPixels"][1]=[0,0]
    no_weight=deepcopy(detector)
    no_weight["observations"][0]["weights"][0]=0
    nonfinite=deepcopy(detector)
    nonfinite["observations"][1]["values"][0]=float("nan")
    bad=[
        ("no_mask_effect",mock(controls,["ignored","ignored"])),
        ("inconsistent_scales",mock(controls,["detector","reference"])),
        ("reserved_bit_changed_pixels",reserved),
        ("missing_scale_variant",missing),
        ("wrong_build",{**detector,"build":1706}),
        ("other_archive",{**detector,"fixtureSha256":"a"*64}),
        ("wrong_probe",wrong_point),
        ("zero_weight",no_weight),
        ("nonfinite_intensity",nonfinite),
    ]
    failures=[]
    for name,value in bad:
        try:
            assess(value,controls)
        except ValueError as error:
            failures.append(dict(case=name,error=str(error)))
        else:
            raise AssertionError(f"Incorrect acceptance: {name}")
    try:
        decode(b'{"build":1719,"build":1706}')
    except ValueError as error:
        failures.append(dict(case="duplicate_json_field",error=str(error)))
    else:
        raise AssertionError("Duplicate key accepted")
    return dict(schema="BKL046_ACS_XDRZ_NUMERIC_ASSESSOR_TEST_V1",fixtureSha256=PIN,
                accepted=["detector","reference"],rejected=failures,syntheticOnly=True,nativeExecutions=0)


if __name__=="__main__":
    mode,archive,target,*rest=sys.argv[1:]
    controls=reference(Path(archive))
    if mode=="test" and not rest:
        data=self_test(controls)
    elif mode=="assess" and len(rest)==1:
        data=assess(decode(Path(rest[0]).read_bytes()),controls)
    else:
        raise ValueError("Invalid arguments")
    with Path(target).open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")

