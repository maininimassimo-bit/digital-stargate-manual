"""Audit BKL-051 F06 dose contrasts using the two exposure midpoints of each pair."""
from argparse import ArgumentParser
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).parent.parent
DESIGN = ROOT/"BKL051-F06-ordine-dose-deriva-20261206"
DESIGN_CODE_SHA = "4ea8aa70fbe31314b597f94ad980352119982fc8f3d05ba54487d7a2639c5157"
DESIGN_REPORT_SHA = "5d422dba98d62b69eb8baf19afbffc39d1344846a101eafe461c525610862e23"
SCHEMA = "BKL051_F06_EQUAL_DURATION_LAG_DOSE_TIMING_INPUT_V1"
HEX = re.compile(r"[0-9a-f]{64}")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pinned(path,want):
    data = path.read_bytes()
    require(sha256(data).hexdigest()==want,f"SOURCE_DIGEST_DIFFERS {path.name}")
    return data


def load():
    scope = {"__name__":"fixed_f06_dose_design"}
    source = DESIGN/"verifica.py"
    exec(compile(pinned(source,DESIGN_CODE_SHA),str(source),"exec"),scope)
    report = json.loads(pinned(DESIGN/"riscontro-verificato.json",DESIGN_REPORT_SHA))
    return scope,report


def read_sessions(source, design):
    require(source["schema"]==SCHEMA,"SCHEMA_DIFFERS")
    duration=source["durationTicks"]
    require(type(duration) is int and duration>0,"DURATION_REQUIRED")
    mode=source["orderModel"]
    require(mode in ("original","permuted"),"ORDER_MODEL_UNKNOWN")
    first = design["existingSequenceBothSessions"]
    second = first if mode=="original" else design["minimaxSecondSessionOrderUnderUnitPairNoise"]
    sessions = source["sessions"]
    require(len(sessions)==2 and len({s["id"] for s in sessions})==2,"SESSION_IDENTITY_DIFFERS")
    require(len({s["timingReceiptSha256"] for s in sessions})==2,"TIMING_RECEIPT_REUSED")
    rows = []
    used=set()
    for visit,(session,expected) in enumerate(zip(sessions,(first,second),strict=True)):
        require(bool(HEX.fullmatch(session["timingReceiptSha256"])),"TIMING_RECEIPT_DIGEST_DIFFERS")
        pairs=session["pairs"]
        require([p["level"] for p in pairs]==expected,"DOSE_ORDER_DIFFERS")
        require([p["ordinal"] for p in pairs]==list(range(1,7)),"PAIR_ORDINAL_DIFFERS")
        previous_end=None
        raw_times=[]
        for pair in pairs:
            a,b=(f["startTick"] for f in pair["frames"])
            for frame in pair["frames"]:
                digest=frame["sha256"]
                require(bool(HEX.fullmatch(digest)) and digest not in used,"FRAME_DIGEST_DIFFERS_OR_REUSED")
                require(frame["durationTicks"]==duration,"FRAME_DURATION_DIFFERS")
                used.add(digest)
            require(type(a) is type(b) is int and a>=0 and b>=a+duration
                    and (previous_end is None or a>=previous_end),"EXPOSURE_TIME_OVERLAP_OR_REGRESSION")
            require(type(pair["responseAvailable"]) is bool,"RESPONSE_AVAILABILITY_REQUIRED")
            previous_end=b+duration
            raw_times.append((F(a)+F(duration,2),F(b)+F(duration,2)))
        origin = raw_times[0][0]
        span = raw_times[-1][-1]-origin
        require(span>0,"SESSION_SPAN_DIFFERS")
        for pair,(a,b) in zip(pairs,raw_times,strict=True):
            x,y = 2*(a-origin)/span-1,2*(b-origin)/span-1
            moments = tuple((x**k+y**k)/2 for k in (1,2,3))
            rows.append((visit,pair["ordinal"],pair["level"],moments,pair["responseAvailable"]))
    require(len(used)==24,"FRAME_COUNT_DIFFERS")
    return rows


def fit(rows, used, estimator, contrasts, dot):
    features = []
    for i in used:
        visit,ordinal,level,(t,t2,t3),response=rows[i]
        drift = (1,t,t2)
        features.append((int(level=="middle"),int(level=="high"),*(drift if visit==0 else (0,0,0)),
                         *(drift if visit==1 else (0,0,0))))
    columns=list(zip(*features,strict=True))
    output={}
    for name,target in contrasts.items():
        w=estimator(columns,target+(0,)*6)
        if w is None:
            output[name]=None
            continue
        cubic=[]
        naive_quadratic=[]
        for visit in range(2):
            cubic.append(dot(w,[rows[i][3][2] if rows[i][0]==visit else 0 for i in used]))
            naive_quadratic.append(dot(w,[rows[i][3][0]**2 if rows[i][0]==visit else 0 for i in used]))
        output[name] = {
            "weights":[str(x) for x in w],"unitPairNoiseVariance":str(dot(w,w)),
            "normalizedCubicDriftTransferBySession":[str(x) for x in cubic],
            "normalizedSquareOfMeanTimeTransferBySession":[str(x) for x in naive_quadratic],
            "fitsOffsetLinearAndAverageSquaredExposureTimeBySession":True,
        }
    return output


def evaluate(source):
    methods,design=load()
    rows=read_sessions(source,design)
    fit_full = lambda used:fit(rows,used,methods["estimator"],methods["CONTRASTS"],methods["dot"])
    active=[i for i,row in enumerate(rows) if row[-1]]
    require(active,"ALL_PAIR_RESPONSES_MISSING")
    observed=fit_full(active)
    omitted=[]
    if len(active)>1:
        for i in active:
            alternative=fit_full([j for j in active if j!=i])
            omitted.append({"omittedVisitOrdinal":[rows[i][0]+1,rows[i][1]],
                            "lostContrasts":[name for name,r in alternative.items()
                                             if r is None and observed[name] is not None],
                            "finiteVarianceRatios":{
                                name:str(F(value["unitPairNoiseVariance"])/F(observed[name]["unitPairNoiseVariance"]))
                                for name,value in alternative.items() if value is not None and observed[name] is not None
                            }})
    return {
        "schema":"BKL051_F06_EQUAL_DURATION_LAG_DOSE_TIMING_REPORT_V1","orderModel":source["orderModel"],
        "designReportSha256":DESIGN_REPORT_SHA,
        "pairRows":[{"session":v+1,"ordinal":o,"level":level,"responseAvailable":available,
                     "moment123":[str(t) for t in mom]} for v,o,level,mom,available in rows],
        "weightsReferToActiveRowsOnly":True,"observedAvailability":observed,"oneMorePairOmitted":omitted,
        "unitPairNoiseVarianceIsIllustrative":True,"forCommonDoseContrastsAcrossSessions":True,
        "inputTimingAuthenticityVerified":False,"physicalGainQualified":False,
        "admissionRequested":False,"scientificClosure":False,
    }


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    raw=args.input.read_bytes()
    report=evaluate(json.loads(raw))
    report["inputSha256"]=sha256(raw).hexdigest()
    with args.output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
