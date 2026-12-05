"""Audit estimability and acquisition counts for the F06 reconnect contrasts."""
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from itertools import combinations,product
import json
from pathlib import Path
import sys

root,runtime,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np

def require(test,code):
    if not test:
        raise ValueError(code)

def read(path,pin):
    blob=path.read_bytes()
    require(sha256(blob).hexdigest()==pin,"F06_RECONNECT_SOURCE_PIN")
    return blob

pins=dict(roster="2aef6057de3920919efb55b785129359dfd6518a5b7473417cb9f76959cfa877",
          analysis="8392a1764ee4e43f231872a40c61b3ec96110b78eb6dab5be5a8819dad7674e5")
capture=root/"BKL051-F06-fascicolo-acquisizione-695A-M-20261204"
roster=read(capture/"sequenza-240-pose.csv",pins["roster"])
analysis=json.loads(read(root/"BKL051-F06-analisi-corretta-ordine-20261204"/"riscontro.json",pins["analysis"]))
require(not analysis["reconnectEffectRequalified"],"F06_RECONNECT_ALREADY_QUALIFIED")
slots=list(csv.DictReader(StringIO(roster.decode("utf-8-sig"))))
require(len(slots)==240,"F06_RECONNECT_ORIGINAL_FRAME_COUNT")

def exact_rank(rows):
    a=[[Fraction(int(x)) for x in row] for row in rows]
    n=0
    for i in range(len(a[0])):
        pivot=next((k for k in range(n,len(a)) if a[k][i]),None)
        if pivot is None:
            continue
        a[n],a[pivot]=a[pivot],a[n]
        den=a[n][i]
        a[n]=[v/den for v in a[n]]
        for k in range(n+1,len(a)):
            w=a[k][i]
            if w:
                a[k]=[p-w*q for p,q in zip(a[k],a[n],strict=True)]
        n+=1
        if n==len(a):
            break
    return n

def frozen(session):
    ordered=sorted((r for r in slots if r["frame"]=="1" and r["gapLabel"]=="connection"
                    and r["session"]==str(session)),key=lambda r:int(r["blockSequence"]))
    require(len(ordered)==4,"F06_RECONNECT_FROZEN_PAIR_COUNT")
    result=[]
    for lo,hi in zip(ordered[::2],ordered[1::2],strict=True):
        require(lo["durationLabel"]==hi["durationLabel"] and {lo["connectionArm"],hi["connectionArm"]}
                =={"reconnect","remain_connected"},"F06_RECONNECT_PAIR_IDENTITY")
        order=1 if hi["connectionArm"]=="reconnect" else -1
        result.append((lo["durationLabel"],order))
    return result

def rows_from_pairs(plan,gaps=None):
    rows=[]
    for index,(dur,direction) in enumerate(plan):
        left,right=2*index,2*index+1
        r,c=(right,left) if direction==1 else (left,right)
        rows.append([int(dur=="D1"),int(dur=="D2"),r-c,r*r-c*c,0 if gaps is None else gaps[index]])
    return rows

def estimable(rows,column):
    unit=[0]*len(rows[0])
    unit[column]=1
    return exact_rank([*rows,unit])==exact_rank(rows)

def choose_balanced(session):
    # A and B have one pair in each ordering, for each duration.
    flip=1 if session==1 else -1
    return [("D1",flip),("D1",-flip),("D2",-flip),("D2",flip)]

def choose_full(session):
    directions=(1,-1) if session==1 else (-1,1)
    profiles=((22,-11,6,21,-24,8),(10,-23,18,3,-16,11))
    gap=profiles[session-1]
    choices=[]
    for d1 in combinations(range(6),3):
        duration=["D1" if idx in d1 else "D2" for idx in range(6)]
        for order in product(directions,repeat=6):
            if any(len({s for dd,s in zip(duration,order,strict=True) if dd==d})!=2 for d in ("D1","D2")):
                continue
            model=rows_from_pairs(list(zip(duration,order,strict=True)),gap)
            if np.linalg.matrix_rank(np.asarray(model,dtype=float))!=5:
                continue
            nums=np.asarray(model,dtype=float)
            norms=np.linalg.norm(nums,axis=0)
            condition=float(np.linalg.cond(nums/norms))
            choices.append((condition,tuple(zip(duration,order,strict=True)),gap,model))
    require(bool(choices),"F06_RECONNECT_NO_FULL_DESIGN")
    condition,plan,gap,model=min(choices,key=lambda item:item[0])
    require(exact_rank(model)==5,"F06_RECONNECT_EXACT_RANK")
    return condition,plan,gap,model

def direct_pair_means(plan,values):
    return [float(np.mean([v for (d,_),v in zip(plan,values,strict=True) if d==dur])) for dur in ("D1","D2")]

def fit(model,values):
    x=np.asarray(model,dtype=float)
    y=np.asarray(values,dtype=float)
    b,_,rank,_=np.linalg.lstsq(x,y,rcond=None)
    require(rank==x.shape[1],"F06_RECONNECT_RANK")
    return b

def reject(test,code):
    try:
        test()
    except ValueError as exc:
        require(str(exc)==code,"F06_RECONNECT_UNEXPECTED_NEGATIVE")
        return code
    raise ValueError("F06_RECONNECT_MISSED_NEGATIVE")

entries=[]; negative=[]
for session in (1,2):
    old=frozen(session)
    model=[r[:3] for r in rows_from_pairs(old)]
    true_effect=np.array([.8+session,.35-session])
    slope=1.5 if session==1 else -.25
    curvature=.075 if session==1 else -.045
    gap_slope=.012 if session==1 else -.02
    simulated_old=np.asarray(model)@np.r_[true_effect,slope]
    require(not any(estimable(model,d) for d in (0,1)),"F06_RECONNECT_UNEXPECTED_FROZEN_IDENTIFIABILITY")
    balanced=choose_balanced(session)
    x4=np.asarray(rows_from_pairs(balanced),dtype=float)
    linear=x4[:,:3]@np.r_[true_effect,slope]
    later=x4[:,:4]@np.r_[true_effect,slope,curvature]
    stable=direct_pair_means(balanced,linear)
    biased=direct_pair_means(balanced,later)
    require(np.max(np.abs(np.asarray(stable)-true_effect))<1e-12
            and min(np.abs(np.asarray(biased)-true_effect))>.01,"F06_RECONNECT_BALANCED_FIXTURE")
    condition,plan,gaps,x6=choose_full(session)
    expected=np.r_[true_effect,slope,curvature,gap_slope]
    y=np.asarray(x6,dtype=float)@expected
    fit_full=fit(x6,y)
    max_error=float(np.max(np.abs(fit_full-expected)))
    require(max_error<1e-10,"F06_RECONNECT_FULL_FIXTURE")
    aliased=[r[:4]+[r[0]*22+r[1]*-11] for r in x6]
    negative.append(reject(lambda:fit(aliased,y),"F06_RECONNECT_RANK"))
    negative.append(reject(lambda:fit(model,simulated_old),"F06_RECONNECT_RANK"))
    negative.append(reject(lambda:fit([r[:4]+[0] for r in x6],y),"F06_RECONNECT_RANK"))
    entries.append(dict(session=session,truth=true_effect.tolist(),frozen=dict(
        rank=exact_rank(model),estimableEffects=[estimable(model,i) for i in (0,1)],
        contrastsWithSlope=simulated_old.tolist(),slope=slope),
        fourPairExample=dict(plan=balanced,linearRecovered=stable,linearPlusQuadraticUnadjusted=biased),
        sixPairExample=dict(plan=plan,syntheticGapDifferencesMs=gaps,columnNormalizedCondition=condition,
                            rank=5,residualDegreesOfFreedom=1,maximumAbsoluteFitError=max_error)))
budget={"current":240,"fourPairsPerSession":288,"sixPairsPerSession":336}
require(all(total==2*(16+2*pairs)*6 for pairs,total in zip((2,4,6),budget.values(),strict=True)),
        "F06_RECONNECT_INCORRECT_FRAME_COUNT")
report=dict(schema="BKL051_F06_RECONNECT_DRIFT_IDENTIFIABILITY_V1",pins=pins,
            frameBudget=budget,pairedResults=entries,negativeControls=negative,
            examplesAreOperational=False,clockAndGapNeedPhysicalVerification=True,
            cameraAcquired=False,pixInsightStarted=False,nativeAdmissionRequested=False,scientificClosures=0)
with out.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
