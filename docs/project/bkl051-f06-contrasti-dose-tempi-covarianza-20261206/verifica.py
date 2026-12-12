"""Bind dose, timing and covariance by original frame identity and propagate signed weights."""
from argparse import ArgumentParser
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
TIMING = ROOT/"BKL051-F06-tempi-coppie-dose-20261206/verifica.py"
TIMING_SHA = "2dec8926ca73e1e177fc257ee0cb25860b67fb51ea83c7788b240d702469c474"
COVARIANCE = ROOT/"BKL051-F06-proposta-dose-covarianza-20261206/verifica.py"
COVARIANCE_SHA = "52c4e12ef61bfd0cf7a2ddc421893462f84859dfeb3960d7333c0b0c76481f6b"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def load(path, expected):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==expected,f"SOURCE_DIGEST_DIFFERS {path.name}")
    scope={"__file__":str(path),"__name__":"fixed_f06_analysis"}
    exec(compile(raw,str(path),"exec"),scope)
    return scope


def weighted(weights, intervals):
    low=F(0)
    high=F(0)
    for w,(a,b) in zip(weights,intervals,strict=True):
        x,y=w*a,w*b
        low+=min(x,y)
        high+=max(x,y)
    return low,high


def encode(interval):
    return [str(x) for x in interval]


def evaluate(covariance, timing):
    cv=load(COVARIANCE,COVARIANCE_SHA)
    tm=load(TIMING,TIMING_SHA)
    require(covariance["schema"]==cv["SCHEMA"],"COVARIANCE_SCHEMA_DIFFERS")
    times=tm["evaluate"](timing)
    unit=covariance["monitorDoseUnit"]
    require(isinstance(unit,str) and bool(unit.strip()),"MONITOR_UNIT_REQUIRED")
    settings=covariance["settings"]
    require(set(settings)=={"instrument","serial","durationUs","gain","offset","temperatureSetpointC","binning"}
            and bool(settings["serial"]), "SETTINGS_SCHEMA")
    ticks=timing["clockTicksPerSecond"]
    require(type(ticks) is int and ticks>0 and
            F(timing["durationTicks"]*1000000,ticks)==cv["number"](settings["durationUs"]),
            "DURATION_DOES_NOT_MATCH_TIMING")
    a,b=covariance["sessions"],timing["sessions"]
    require(len(a)==len(b)==2 and len({s["monitorSha256"] for s in a})==2,"SESSION_OR_MONITOR_REUSED")
    rows=[]
    known=set()
    bands={level:[] for level in cv["LEVELS"]}
    for session,clock in zip(a,b,strict=True):
        ident, monitor=session["id"],session["monitorSha256"]
        require(ident==clock["id"] and bool(cv["DIGEST"].fullmatch(monitor)), "SESSION_OR_MONITOR_DIFFERS")
        darks=session["darkPairs"]
        require(len(darks)==2 and all(p["dose"]==["0","0"] for p in darks),"DARK_ZERO_PAIR_COUNT_DIFFERS")
        dark_read = [cv["read_pair"](p,settings,ident,monitor,known) for p in darks]
        dark={lag:cv["hull"]([d[lag] for d in dark_read]) for lag in cv["LAGS"]}
        for pair,time in zip(session["flatPairs"],clock["pairs"],strict=True):
            leaves=[f["sha256"] for f in time["frames"]]
            require(pair["sequence"]==time["ordinal"] and pair["level"]==time["level"]
                    and pair["frames"]==leaves, "FLAT_TIMING_BINDING_DIFFERS")
            if time["responseAvailable"]:
                values=cv["read_pair"](pair,settings,ident,monitor,known)
            else:
                require(pair.get("covarianceADU2") is None,"UNAVAILABLE_RESPONSE_HAS_VALUES")
                require(pair["settings"]==settings and pair["session"]==ident and pair["monitorSha256"]==monitor,
                        "UNAVAILABLE_RESPONSE_METADATA_DIFFERS")
                require(not (known&set(leaves)),"SOURCE_FRAME_REUSED")
                known.update(leaves)
                values=None
            dose=cv["bounds"](pair["dose"])
            require(dose[0]>0,"FLAT_DOSE_NOT_POSITIVE")
            bands[time["level"]].append(dose)
            if values is None:
                continue
            qlo,qhi=cv["bounds"](pair["scaling"])
            require(qlo>0,"INVALID_FLAT_SCALE")
            k=(1+qlo*qlo)/2,(1+qhi*qhi)/2
            corrected={}
            for lag,y in values.items():
                add=[a*b for a,b in product(k,dark[lag])]
                corrected[lag]=(y[0]-max(add),y[1]-min(add))
            rows.append((dose,corrected))
    require(len(known)==32,"TOTAL_ORIGINAL_FRAME_COUNT_DIFFERS")
    levels=cv["LEVELS"]
    dose_bands={level:cv["hull"](band) for level,band in bands.items()}
    require(all(dose_bands[a][1]<dose_bands[b][0] for a,b in zip(levels,levels[1:])),
            "MONITOR_BANDS_OVERLAP_ACROSS_SESSIONS")

    report={}
    for name,item in times["observedAvailability"].items():
        if item is None:
            report[name]={"status":"CONTRAST_NOT_ESTIMABLE"}
            continue
        w=[F(x) for x in item["weights"]]
        dose=weighted(w,[row[0] for row in rows])
        cross={}
        for lag in cv["LAGS"]:
            box=weighted(w,[row[1][lag] for row in rows])
            direction=("POSITIVE" if box[0]>0 else "NEGATIVE" if box[1]<0 else "UNRESOLVED")
            cross[lag]={"adjustedCovarianceContrastADU2":encode(box),
                        "direction":direction if dose[0]>0 else "UNRESOLVED_EFFECTIVE_DOSE"}
        report[name]={"status":"ESTIMATED_INTERVAL",
                      "effectiveDoseContrast":encode(dose),"covarianceByLag":cross,
                      "unitPairNoiseVariance":item["unitPairNoiseVariance"],
                      "normalizedCubicDriftTransferBySession":item["normalizedCubicDriftTransferBySession"]}
    return {
        "schema":"BKL051_F06_EQUAL_DURATION_LAG_DOSE_PAIRED_INTERVAL_V1",
        "timingVerifierSha256":TIMING_SHA,"covarianceVerifierSha256":COVARIANCE_SHA,
        "clockOrder":timing["orderModel"],"physicalOriginalFrameCountClaimedByInput":len(known),
        "responsePairsUsed":len(rows),"globalDoseBands":{key:encode(v) for key,v in dose_bands.items()},
        "monitorDoseUnit":unit,"contrasts":report,"boundsAreDeterministicNotConfidenceIntervals":True,
        "conditionalOnCommonDoseBandContrastsAndQuadraticDrift":True,
        "endToEndSourceAuthenticationVerified":False,"physicalGainQualified":False,
        "admissionRequested":False,"scientificClosure":False,
    }


def main():
    parser=ArgumentParser(description=__doc__)
    for name in ("covariance","timing","output"):
        parser.add_argument(name,type=Path)
    arg=parser.parse_args()
    c,t=arg.covariance.read_bytes(),arg.timing.read_bytes()
    result=evaluate(json.loads(c),json.loads(t))
    result.update(covarianceInputSha256=sha256(c).hexdigest(),timingInputSha256=sha256(t).hexdigest())
    with arg.output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
