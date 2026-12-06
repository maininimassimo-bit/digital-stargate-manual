"""Evaluate the proposed F06 dose/lag diagnostic on already-bound interval inputs."""
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
import sys

SCHEMA = "BKL051_F06_EQUAL_DURATION_LAG_DOSE_INPUT_V1"
LEVELS = ("low", "middle", "high")
LAGS = ("horizontal1", "horizontal2", "vertical1")
DIGEST = re.compile(r"[a-f0-9]{64}")


def require(ok, name):
    if not ok:
        raise ValueError(name)


def number(value):
    require(isinstance(value, str), "DECIMAL_STRINGS_REQUIRED")
    n = Decimal(value)
    require(n.is_finite(), "FINITE_VALUES_REQUIRED")
    return Fraction(n)


def bounds(raw):
    require(isinstance(raw, list) and len(raw)==2, "INTERVAL_SHAPE")
    low, high = map(number,raw)
    require(low<=high,"INTERVAL_REVERSED")
    return low, high


def hull(intervals):
    return min(a for a,_ in intervals), max(b for _,b in intervals)


def slope(x1,x2,y1,y2):
    delta = (x2[0]-x1[1],x2[1]-x1[0])
    require(delta[0]>0,"DOSE_BANDS_OVERLAP")
    numerator = y2[0]-y1[1], y2[1]-y1[0]
    possible=[y/x for y,x in product(numerator,delta)]
    return min(possible),max(possible)


def output_interval(value):
    return [str(n) for n in value]


def read_pair(pair, settings, session, monitor, known):
    require(pair["settings"]==settings,"ACQUISITION_SETTINGS_DIFFER")
    require(pair["session"]==session,"PAIR_SESSION_DIFFERS")
    hashes=pair["frames"]
    require(isinstance(hashes,list) and len(hashes)==2 and len(set(hashes))==2
            and all(isinstance(s,str) and DIGEST.fullmatch(s) for s in hashes),"SOURCE_FRAME_DIGESTS")
    require(not(known & set(hashes)),"SOURCE_FRAME_REUSED")
    known.update(hashes)
    require(pair["monitorSha256"]==monitor,"MONITOR_BINDING_DIFFERS")
    require(set(pair["covarianceADU2"])==set(LAGS),"LAGS_DIFFER")
    return {k:bounds(v) for k,v in pair["covarianceADU2"].items()}


def evaluate(source):
    require(source["schema"]==SCHEMA,"SCHEMA_DIFFERS")
    require(isinstance(source["monitorDoseUnit"],str) and bool(source["monitorDoseUnit"].strip()),"MONITOR_UNIT_REQUIRED")
    settings=source["settings"]
    require(set(settings)=={"instrument","serial","durationUs","gain","offset","temperatureSetpointC","binning"},
            "SETTINGS_SCHEMA")
    require(bool(settings["serial"]) and number(settings["durationUs"])>0,"MISSING_CAMERA_OR_DURATION")
    require(len(source["sessions"])==2 and len({s["id"] for s in source["sessions"]})==2,"SESSION_COUNT")
    require(len({s["monitorSha256"] for s in source["sessions"]})==2,"MONITOR_ORIGINAL_REUSED")
    known=set()
    sessions=[]
    order=LEVELS+tuple(reversed(LEVELS))
    for session in source["sessions"]:
        mid=session["monitorSha256"]
        require(isinstance(mid,str) and DIGEST.fullmatch(mid),"MONITOR_DIGEST")
        require(len(session["darkPairs"])==2,"DARK_PAIR_COUNT")
        require([p["level"] for p in session["flatPairs"]]==list(order),"COUNTERBALANCED_DOSE_ORDER")
        require([p["sequence"] for p in session["flatPairs"]]==list(range(1,7)),"EXPOSURE_SEQUENCE")
        dark_values=[read_pair(p,settings,session["id"],mid,known) for p in session["darkPairs"]]
        for dark in session["darkPairs"]:
            require(dark["dose"]==["0","0"],"DARK_DOSE_NOT_ZERO")
        dark={lag:hull([v[lag] for v in dark_values]) for lag in LAGS}
        dose={level:[] for level in LEVELS}
        corrected={level:{lag:[] for lag in LAGS} for level in LEVELS}
        for pair in session["flatPairs"]:
            raw=read_pair(pair,settings,session["id"],mid,known)
            illumination=bounds(pair["dose"])
            require(illumination[0]>0,"FLAT_DOSE_NOT_POSITIVE")
            qlo,qhi=bounds(pair["scaling"])
            require(qlo>0,"INVALID_FLAT_SCALE")
            k=(1+qlo*qlo)/2,(1+qhi*qhi)/2
            level=pair["level"]
            dose[level].append(illumination)
            for lag in LAGS:
                projected=tuple(x*y for x,y in product(k,dark[lag]))
                corrected[level][lag].append((raw[lag][0]-max(projected),raw[lag][1]-min(projected)))
        doses={level:hull(dose[level]) for level in LEVELS}
        cov={level:{lag:hull(corrected[level][lag]) for lag in LAGS} for level in LEVELS}
        comparisons={}
        for lag in LAGS:
            slopes=[slope(doses[a],doses[b],cov[a][lag],cov[b][lag])
                    for a,b in zip(LEVELS,LEVELS[1:])]
            direction=("POSITIVE" if all(x[0]>0 for x in slopes) else
                       "NEGATIVE" if all(x[1]<0 for x in slopes) else "UNRESOLVED")
            comparisons[lag]={"doseSlopeBounds":[output_interval(x) for x in slopes],"direction":direction}
        sessions.append({"session":session["id"],
                         "doseBands":{key:output_interval(val) for key,val in doses.items()},
                         "additiveDarkCovarianceBoundsADU2":{key:output_interval(val) for key,val in dark.items()},
                         "darkCorrectedCovarianceBoundsADU2":{
                             key:{lag:output_interval(v) for lag,v in row.items()} for key,row in cov.items()},
                         "contrasts":comparisons})
    require(len(known)==32,"SOURCE_FRAME_COUNT")
    statuses={}
    for lag in LAGS:
        directions={s["contrasts"][lag]["direction"] for s in sessions}
        statuses[lag]=directions.pop() if directions in ({"POSITIVE"},{"NEGATIVE"}) else "UNRESOLVED"
    return {"schema":"BKL051_F06_EQUAL_DURATION_LAG_DOSE_REPORT_V1","sourceFrameDigests":sorted(known),
            "monotoneDirectionsAcrossSessions":statuses,"sessions":sessions,
            "monitorDoseUnit":source["monitorDoseUnit"], "boundsEncoding":"Exact rational strings",
            "projectionAssumesAdditiveCovarianceEqualWithinPair":True,"endToEndSourceAuthenticationVerified":False,
            "physicalGainQualified":False,"scientificClosure":False,"admissionRequested":False}


def main(input_path, output_path):
    raw=input_path.read_bytes()
    receipt=evaluate(json.loads(raw))
    receipt["inputSha256"]=sha256(raw).hexdigest()
    with output_path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(receipt,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))