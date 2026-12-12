"""Qualify an order-adjusted F06 estimator on the pinned laboratory roster only."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

root,runtime,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np

def require(test,code):
    if not test:
        raise ValueError(code)

def verified(path,pin):
    blob=path.read_bytes()
    require(sha256(blob).hexdigest()==pin,"F06_ORDER_CANDIDATE_PIN")
    return json.loads(blob)

pins=dict(candidate="caf2bdba2d8e59496ac706b870520e0ef46c820b2902f19498025457a819dd56",
          frozen="e046eb411d3043e5d2ce1a5f615fbe6eff52e8d4eee00199ae06976555021333",
          intakeFixture="2dfce8555968cb96a8d01b1b45f9c9a31b910465d4d1cf0e0e8d62ac71c53e7f")
lab=root/"BKL051-F06-variante-ordine-telemetria-20261204"
candidate=verified(lab/"variante-solo-laboratorio.json",pins["candidate"])
frozen=verified(root/"BKL051-F06-confondimento-ordine-pausa-20261204"/"riscontro.json",pins["frozen"])
receipt=verified(lab/"riscontro-definitivo.json",pins["intakeFixture"])
require(candidate["operational"] is False and receipt["candidateSha256"]==pins["candidate"]
        and receipt["checkedHeaders"]==receipt["checkedByteStreams"]==240
        and receipt["actualCameraAcquisition"] is False,"F06_ORDER_LAB_SCOPE")
labels=("firstMinusLaterMedian","laterPair1","laterPair2")

def prepare(records,session):
    items=sorted((r for r in records if r["session"]==session),key=lambda r:(r["block"],r["position"]))
    require([(r["block"],r["position"]) for r in items]==[(i,j) for i in range(1,5) for j in range(1,5)],
            "F06_ORDER_BLOCKS")
    keys=[(r["gap"],r["durationChange"],r["targetDuration"]) for r in items]
    cells=sorted(set(keys))
    require(len(cells)==8 and all(keys.count(cell)==2 for cell in cells),"F06_ORDER_CELLS")
    X=[]
    for row,key in zip(items,keys,strict=True):
        require((row["targetDuration"]!=row["priorDuration"])==(row["durationChange"]=="switch"),
                "F06_ORDER_DURATIONS")
        X.append([1]+[int(row["block"]==i) for i in (2,3,4)]+
                 [int(row["position"]==i) for i in (2,3,4)]+[int(key==cell) for cell in cells[1:]])
    rows=[f"{session}:connected:{r['block']}:{r['position']}" for r in items]
    require(len(set(rows))==16,"F06_ORDER_DUPLICATE")
    contrasts=[]
    for delta,which in (("switch",("short","long")),("pause",("stay","switch"))):
        for other in which:
            for d in ("D1","D2"):
                lo,hi=((other,"stay",d),(other,"switch",d)) if delta=="switch" else (("short",other,d),("long",other,d))
                contrasts.append((delta,other,d,[0]*7+[int(hi==cell)-int(lo==cell) for cell in cells[1:]]))
    return rows,np.asarray(X,dtype=float),contrasts,keys

def coefficients(X,Y):
    V,_,rank,singular=np.linalg.lstsq(X,Y,rcond=None)
    require(rank==X.shape[1],"F06_ORDER_RANK")
    return V,float(singular[0]/singular[-1])

def list_contrasts(contrasts,V):
    return [{"effect":kind,"heldCondition":condition,"duration":duration,
             "estimates":dict(zip(labels,np.asarray(row)@V,strict=True))}
            for kind,condition,duration,row in contrasts]

def analyze(records,session,observations):
    order,X,contrasts,_=prepare(records,session)
    by={}
    for entry in observations:
        code=entry["block"]
        require(code in order and code not in by,"F06_ORDER_OBSERVATION_ROSTER")
        raw=entry["controls"]
        require(len(raw)==2,"F06_ORDER_CONTROLS")
        by[code]=[entry["first"],*raw]
    require(set(by)==set(order),"F06_ORDER_OBSERVATION_ROSTER")
    Y=np.asarray([by[k] for k in order],dtype=float)
    require(Y.shape==(16,3) and np.isfinite(Y).all(),"F06_ORDER_OBSERVATION_VALUE")
    fit,condition=coefficients(X,Y)
    unsquared=Y-X@fit
    own=list_contrasts(contrasts,fit)
    quadratic=(np.arange(16)-7.5)**2
    alternative=np.column_stack((X,quadratic))
    if np.linalg.matrix_rank(alternative)==15:
        independent,cond2=coefficients(alternative,Y)
        alternative_model=dict(rank=15,residualDegreesOfFreedom=1,condition=cond2,
                               contrasts=list_contrasts(contrasts,independent[:14]))
    else:
        alternative_model=dict(rank=int(np.linalg.matrix_rank(alternative)),estimable=False)
    accept=[]; deficient=[]
    for i,slot in enumerate(order):
        keep=np.arange(16)!=i
        if np.linalg.matrix_rank(X[keep])!=14:
            deficient.append(slot)
        else:
            V,_=coefficients(X[keep],Y[keep])
            accept.append([r["estimates"]["firstMinusLaterMedian"] for r in list_contrasts(contrasts,V)])
    # Leave-one-out spread is a sensitivity diagnostic, never a confidence interval.
    spread=[dict(minimum=float(np.min(v)),maximum=float(np.max(v))) for v in np.asarray(accept).T] if accept else []
    return dict(session=session,fullRank=14,residualDegreesOfFreedom=2,condition=condition,
                adjustedContrasts=own,absoluteQuadraticSensitivity=alternative_model,
                residualRmsByOutcome=dict(zip(labels,np.sqrt(np.mean(unsquared**2,axis=0)),strict=True)),
                omissionMaintainingRank=len(accept),omissionLosingRank=deficient,
                leaveOneBlockOutFirstContrastRanges=spread)

def planted(records,session,extra_drift=0.):
    order,X,contrasts,keys=prepare(records,session)
    p=np.asarray([int(gap=="long") for gap,_,_ in keys],float)
    s=np.asarray([int(change=="switch") for _,change,_ in keys],float)
    d=np.asarray([int(dur=="D2") for _,_,dur in keys],float)
    # Opposite trends across sessions and different nuisance slopes for the controls.
    base=-4+3.1*session
    effect=1.5*p+2.*s+3.5*d+.25*p*s-.5*s*d+.25*p*d+.125*p*s*d
    seq=np.arange(16,dtype=float)
    pos=seq%4
    nuisance=(-1.)**session*(.875+session)*(seq-7.5)+(pos-1.5)**2+base
    nonadditive=extra_drift*(seq-7.5)**2
    data=[dict(block=block,first=float(effect[i]+nuisance[i]+nonadditive[i]),
               controls=[float(nuisance[i]*.3),float(nuisance[i]*-.8)])
          for i,block in enumerate(order)]
    known_init=np.linalg.lstsq(X,effect,rcond=None)[0]
    return data,[float(np.asarray(row)@known_init) for *_,row in contrasts]

def errors(report,known,field="adjusted"):
    rows=report["adjustedContrasts"] if field=="adjusted" else report["absoluteQuadraticSensitivity"]["contrasts"]
    vals=np.asarray([row["estimates"]["firstMinusLaterMedian"] for row in rows])
    return float(np.max(np.abs(vals-known))),float(max(abs(row["estimates"][key]) for row in rows for key in labels[1:]))

def reject(test,code):
    try:
        test()
    except ValueError as exc:
        require(str(exc)==code,"F06_ORDER_UNEXPECTED_REFUSAL:"+str(exc))
        return code
    raise ValueError("F06_ORDER_UNDETECTED_NEGATIVE_CONTROL")

rows=candidate["prospectiveDesign"]["connectedBlocks"]
old=frozen["prospectiveDesign"]["connectedBlocks"]
report=[]; negative=[]
for session in (1,2):
    data,known=planted(rows,session)
    exact=analyze(rows,session,data)
    primary_error,late_error=errors(exact,known)
    require(primary_error<1e-8 and late_error<1e-8,"F06_ORDER_INJECTED_EFFECT")
    nonlinear,_=planted(rows,session,.04)
    stress=analyze(rows,session,nonlinear)
    biased,_=errors(stress,known)
    quadratic,_=errors(stress,known,"quadratic")
    require(biased>.1 and quadratic<1e-8,"F06_ORDER_QUADRATIC_CONTROL")
    report.append(dict(session=session,known=known,primaryMaximumAbsoluteError=primary_error,
                       laterPairMaximumAbsoluteSpuriousEffect=late_error,additiveModel=exact,
                       quadraticDriftPrimaryMaximumAbsoluteError=biased,
                       quadraticDriftExpandedModelMaximumAbsoluteError=quadratic))
    negative.append(reject(lambda:analyze(old,session,data),"F06_ORDER_RANK"))
    negative.append(reject(lambda:analyze(rows,session,data[:-1]),"F06_ORDER_OBSERVATION_ROSTER"))
    duplicate=[*data[:-1],deepcopy(data[0])]
    negative.append(reject(lambda:analyze(rows,session,duplicate),"F06_ORDER_OBSERVATION_ROSTER"))
    nonfinite=deepcopy(data)
    nonfinite[0]["first"]=float("nan")
    negative.append(reject(lambda:analyze(rows,session,nonfinite),"F06_ORDER_OBSERVATION_VALUE"))

result=dict(schema="BKL051_F06_ORDER_ADJUSTED_ESTIMATOR_LAB_V1",pins=pins,syntheticOnly=True,
            results=report,negativeControls=negative,reconnectEffectRequalified=False,
            claimedConfidenceIntervals=False,causalRuleQualified=False,
            physicalCameraAcquired=False,nativeAdmissionRequested=False,scientificClosures=0)
with out.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)
