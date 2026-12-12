"""Audit the frozen BKL-051 F06 roster for order aliasing without changing the plan."""
import ast
from collections import Counter
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
import sys

root,runtime,output=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np

def checked(path,pin):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pin:
        raise ValueError(f"Different content: {path.name}")
    return blob

csv_pin="2aef6057de3920919efb55b785129359dfd6518a5b7473417cb9f76959cfa877"
effect_pin="8f951391ae0d026a402cf1983aa24e98debbbc369ab2293c0caedf723763ba37"
capture=root/"BKL051-F06-fascicolo-acquisizione-695A-M-20261204"
roster=checked(capture/"sequenza-240-pose.csv",csv_pin)
data=list(csv.DictReader(StringIO(roster.decode("utf-8-sig"))))
code=checked(root/"BKL051-F06-profilo-primo-frame-controllato-20261204"/"misura.py",effect_pin)
effect,=[e for e in ast.parse(code.decode()).body if isinstance(e,ast.FunctionDef) and e.name=="effect"]
def need(condition,message):
    if not condition:
        raise ValueError(message)
ns={"need":need}
exec(compile(ast.Module(body=[effect],type_ignores=[]),"<pinned effect>","exec"),ns)

def exact_rank(rows):
    a=[[Fraction(int(x)) for x in row] for row in rows]
    n=0
    for i in range(len(a[0])):
        pivot=next((k for k in range(n,len(a)) if a[k][i]),None)
        if pivot is None:
            continue
        a[n],a[pivot]=a[pivot],a[n]
        quality=a[n][i]
        a[n]=[v/quality for v in a[n]]
        for k in range(n+1,len(a)):
            w=a[k][i]
            if w:
                a[k]=[p-w*q for p,q in zip(a[k],a[n],strict=True)]
        n+=1
        if n==len(a):
            break
    return n

def degrees_of_freedom(rows):
    cells=sorted({(gap,kind,duration) for _,gap,kind,duration in rows})
    orders=[]
    duration=[]
    full=[]
    for index,gap,kind,dur in rows:
        group=(index-1)//4
        pos=(index-1)%4
        nuisance=[1]+[group==g for g in (1,2,3)]+[pos==p for p in (1,2,3)]
        orders.append(nuisance)
        duration.append(nuisance+[dur=="D2"])
        full.append(nuisance+[(gap,kind,dur)==cell for cell in cells[1:]])
    base=exact_rank(orders)
    return dict(orderRank=base,extraDurationDof=exact_rank(duration)-base,
                availableTreatmentCellDof=exact_rank(full)-base,requiredTreatmentCellDof=len(cells)-1)

def parse(session):
    by={(r["blockSequence"],r["frame"]):r for r in data if r["session"]==str(session)}
    need(len(by)==120,"Incomplete or repeated session slots")
    rows=[]
    for seq in range(1,21):
        prior=by[str(seq),"0"]
        first=by[str(seq),"1"]
        need(prior["role"]=="prior" and first["role"]=="target","Unexpected block rules")
        need(all(by[str(seq),str(i)]["durationLabel"]==first["durationLabel"] for i in range(1,6)),
             "Target duration changes within a block")
        if seq<=16:
            rows.append((seq,first["gapLabel"],"stay" if prior["durationLabel"]==first["durationLabel"] else "switch",
                         first["durationLabel"]))
        else:
            rows.append((seq,"connection",first["connectionArm"],first["durationLabel"]))
    return rows

def wrap(test,data):
    model=[]
    for seq,gap,kind,dur in data:
        if gap=="connection":
            key=dict(arm=kind,duration=dur)
        else:
            key=dict(gap=gap,durationChange=kind,targetDuration=dur)
        model.append((key,test(seq),0))
    return ns["effect"]({"session":model},np)[0]

def compare_candidate(connected):
    optimal=None
    for flips in combinations(range(16),8):
        fset=set(flips)
        orient=[(j,g,c,("D2" if d=="D1" else "D1") if i in fset else d)
                for i,(j,g,c,d) in enumerate(connected)]
        by_pos=Counter(((i-1)%4,d) for i,_,_,d in orient)
        by_group=Counter(((i-1)//4,d) for i,_,_,d in orient)
        cells=Counter((g,c,d) for _,g,c,d in orient)
        if set(by_pos.values())!={2} or set(by_group.values())!={2} or set(cells.values())!={2} or len(cells)!=8:
            continue
        rank=degrees_of_freedom(orient)
        if optimal is None or rank["availableTreatmentCellDof"]>optimal[2]["availableTreatmentCellDof"]:
            optimal=(orient,[i+1 for i in flips],rank)
        if rank["availableTreatmentCellDof"]==7:
            break
    if optimal is None:
        raise ValueError("No counterbalanced 8-flip alternative")
    return optimal

def counterbalance_full(connected):
    # Retain exact pause/switch cells and the two-duration count within each
    # quartet. Allow unequal duration counts by position to recover full rank.
    for count in (2,4,6,8):
        for flips in combinations(range(16),count):
            choose=set(flips)
            candidate=[(j,g,c,("D2" if d=="D1" else "D1") if i in choose else d)
                       for i,(j,g,c,d) in enumerate(connected)]
            cells=Counter((g,c,d) for _,g,c,d in candidate)
            by_group=Counter(((i-1)//4,d) for i,_,_,d in candidate)
            if set(cells.values())!={2} or len(cells)!=8 or set(by_group.values())!={2}:
                continue
            rank=degrees_of_freedom(candidate)
            if rank["availableTreatmentCellDof"]==7:
                counts=Counter(((i-1)%4,d) for i,_,_,d in candidate)
                return candidate,rank,[i+1 for i in flips],[counts[pos,"D2"] for pos in range(4)]
    raise ValueError("No complete design in the search family")

def adjusted_control(rows):
    cells=sorted({(gap,kind,duration) for _,gap,kind,duration in rows})
    X=[]
    for index,gap,kind,dur in rows:
        group=(index-1)//4
        pos=(index-1)%4
        X.append([1]+[group==g for g in (1,2,3)]+[pos==p for p in (1,2,3)]
                 +[(gap,kind,dur)==cell for cell in cells[1:]])
    rank=exact_rank(X)
    estimated={"pause":[],"switch":[]}
    for b,g in (("switch","short"),("switch","long"),("pause","stay"),("pause","switch")):
        for d in ("D1","D2"):
            lo,hi=((g,"stay",d),(g,"switch",d)) if b=="switch" else (("short",g,d),("long",g,d))
            vector=[0]*7+[int(hi==c)-int(lo==c) for c in cells[1:]]
            if exact_rank(X+[vector])==rank:
                estimated[b].append([g,d])
    if rank<len(X[0]):
        return dict(estimableConditionalContrasts=estimated)
    X=np.asarray(X,dtype=float)
    known=np.arange(X.shape[1],dtype=float)/4
    expected=X@known
    # Unit drift per chronological slot and a quadratic position term
    # are additive in the quartet and position fixed effects.
    drift=np.asarray([3*i+((i-1)%4-1.5)**2 for i,_,_,_ in rows])
    accepted=np.linalg.lstsq(X,expected+drift,rcond=None)[0]
    error=np.max(np.abs(accepted[7:]-known[7:]))
    if error>1e-8:
        raise ValueError("Adjusted positive control failed")
    return dict(estimableConditionalContrasts=estimated,
                cellCoefficientMaxErrorWithAdditiveOrderDrift=float(error))

def flatten(result,kind):
    return [dict(contrast=key,condition={k:v for k,v in row.items() if k not in ("value","observedGapDifferenceMs")},
                 error=row["value"]) for key in kind for row in result[key]]
tests={
    "absoluteLinear":lambda i:i-8.5,
    "absoluteQuadratic":lambda i:((i-8.5)/4)**2,
    "withinQuartetSymmetric":lambda i:((i-1)%4-1.5)**2,
}
results=[]
for session in (1,2):
    rows=parse(session)
    active=rows[:16]
    need([r[3] for r in active]==["D1","D2","D2","D1"]*4,"Original duration alias changed")
    old_rank=degrees_of_freedom(active)
    alternative,flip_slots,new_rank=compare_candidate(active)
    need(old_rank["extraDurationDof"]==0 and new_rank["extraDurationDof"]==1,"Unexpected rank relationship")
    complete,full_rank,full_flips,positions=counterbalance_full(active)
    contrasts=("durationSwitchMatched","idleMatched","reconnectObservedTiming")
    errors={name:dict(frozen=flatten(wrap(model,rows),contrasts),
                      counterbalancedExample=flatten(wrap(model,alternative+rows[16:]),contrasts),
                      fullyEstimableExample=flatten(wrap(model,complete+rows[16:]),contrasts))
            for name,model in tests.items()}
    injected=lambda i:2. if i in {r[0] for r in rows if r[2]=="switch"} else 0.
    gain=wrap(injected,rows)["durationSwitchMatched"]
    need(all(r["value"]==2. for r in gain),"Positive control drift-free switch not recovered")
    results.append(dict(session=session,frozenRank=old_rank,counterbalancedRank=new_rank,
                        counterbalancedTargetDurationOnlyFlips=flip_slots,positiveControlSwitchRecovered=True,
                        fullyEstimableRank=full_rank,illustrativeFullRankDurationFlips=full_flips,
                        illustrativeFullRankD2CountsByPosition=positions,
                        frozenAdjusted=adjusted_control(active),fullRankAdjusted=adjusted_control(complete),
                        driftLeakage=errors))

report=dict(schema="BKL051_F06_ORDER_ALIAS_EXACT_RANK_V1",designCsvSha256=csv_pin,
            pinnedExistingEffectSha256=effect_pin,sessions=results,
            counterbalancedExampleIsAuthorizedPlan=False,illustrativeDriftOnly=True,
            acquisitionRun=False,pixInsightStarted=False,nativeAdmissionRequested=False)
with output.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
