"""Count exact F06 time-adjusted contrast losses after excluding responses."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys

WEIGHTS="95d2a00d4e6d843ad9d2f87829c0d3a8a7304e79eb21a8b2bc8d6fa7fc382740"
CLOCK="5593da1b8aba130b0d3b5d521d2e73ab8b3eee11f5d9564075753cda615d3eb4"
PRIOR="5251b70b7375b70ce31ac1d49fbaba10cc0f5042c7bf06d8e33d60e2d53c1331"
TIME=("linearElapsedAtFirstResponse","quadraticElapsedAtFirstResponse","quadraticElapsedBeforeFirstMinusMedian")


def pin(path,digest):
    assert sha256(path.read_bytes()).hexdigest()==digest,path
    return path


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def null_basis(rows):
    design=list(zip(*rows,strict=True))
    reduced=[list(map(F,row)) for row in design]
    rank=0
    axes=[]
    n=len(rows)
    for col in range(n):
        pos=next((i for i in range(rank,len(reduced)) if reduced[i][col]),None)
        if pos is None:
            continue
        reduced[rank],reduced[pos]=reduced[pos],reduced[rank]
        pivot=reduced[rank][col]
        reduced[rank]=[v/pivot for v in reduced[rank]]
        for k,r in enumerate(reduced):
            if k!=rank and r[col]:
                reduced[k]=[x-r[col]*y for x,y in zip(r,reduced[rank],strict=True)]
        axes.append(col)
        rank+=1
    vectors=[]
    for free in (j for j in range(n) if j not in axes):
        vector=[F(0)]*n
        vector[free]=F(1)
        for k,j in enumerate(axes):
            vector[j]=-reduced[k][free]
        assert all(dot(vector,col)==0 for col in design)
        vectors.append(vector)
    return vectors


def residual_covariance(rows,solve):
    vectors=null_basis(rows)
    k=len(vectors)
    gram=[[dot(a,b) for b in vectors] for a in vectors]
    inv=[solve(gram,[int(i==j) for j in range(k)]) for i in range(k)]
    basis_rows=list(zip(*vectors,strict=True))
    product=[[dot(x,c) for c in inv] for x in basis_rows]
    projection=[[dot(p,y) for y in basis_rows] for p in product]
    assert all(projection[i][j]==projection[j][i] for i in range(len(rows)) for j in range(len(rows)))
    return projection,k


def excess(q,indices,w):
    rhs=[-w[i] for i in indices]
    subsystem=[[q[i][j] for j in indices] for i in indices]
    if len(indices)==2:
        (a,b),(_,c)=subsystem
        determinant=a*c-b*b
        assert determinant>=0
        if determinant:
            multipliers=[(c*rhs[0]-b*rhs[1])/determinant,(a*rhs[1]-b*rhs[0])/determinant]
        else:
            multipliers=None
    else:
        multipliers=None
    if multipliers is None:
        multipliers=[F(0)]*len(indices)
        pivot=next((i for i,row in enumerate(subsystem) if row[i]),None)
        if pivot is not None:
            multipliers[pivot]=rhs[pivot]/subsystem[pivot][pivot]
    if [dot(a,multipliers) for a in subsystem]!=rhs:
        return None
    penalty=dot(multipliers,rhs)
    assert penalty>=0
    return penalty


def analyze(connected,initial,selection,core,engine,baseline,rows):
    complete=engine["weigh"](connected,initial,[],selection,core)
    labels=[b for b,_ in connected]
    q,residual=residual_covariance(rows,core["solve"])
    assert residual==complete["residualDf"]
    numbers={
        label:(F(term["variancePerUnitNoise"]),[F(term["weights"][b]) for b in labels])
        for label,term in complete["terms"].items() if term["estimable"]
    }
    assert len(numbers)==8 and all(variance==dot(w,w) for variance,w in numbers.values())
    counts=[]
    witnesses=set()
    for count in (1,2):
        tested=0
        lost_cases=0
        lost_terms=0
        biggest=F(0)
        absolute=F(0)
        first_loss=None
        witness=None
        for indices in combinations(range(len(labels)),count):
            tested+=1
            misses=[]
            for term,(variance,w) in numbers.items():
                penalty=excess(q,indices,w)
                if penalty is None:
                    misses.append(term)
                    continue
                ratio=(variance+penalty)/variance
                abs_factor=(variance+penalty)/F(baseline["terms"][term]["variancePerUnitNoise"])
                if ratio>biggest:
                    biggest,witness=ratio,(indices,term)
                absolute=max(absolute,abs_factor)
            if misses:
                lost_cases+=1
                lost_terms+=len(misses)
                if first_loss is None:
                    first_loss=list(misses)
                    witnesses.add(indices)
        indices,key=witness
        witnesses.add(indices)
        counts.append(dict(exclusions=count,scenarios=tested,casesWithLoss=lost_cases,
                           totalLostContrasts=lost_terms,maxFiniteVarianceFactorSameModel=float(biggest),
                           maxFiniteVarianceFactorUnadjustedFull=float(absolute),worstContrast=key,
                           worstExcluded=[labels[i] for i in indices],firstUnestimableContrasts=first_loss))
    for indices in witnesses:
        direct=engine["weigh"](connected,initial,[labels[i] for i in indices],selection,core)
        for name,(variance,w) in numbers.items():
            penalty=excess(q,indices,w)
            verdict=direct["terms"][name]
            assert verdict["estimable"]==(penalty is not None)
            if penalty is not None:
                assert F(verdict["variancePerUnitNoise"])==variance+penalty
    return dict(residualDfFull=complete["residualDf"],cases=counts,verifiedByDirectRefits=len(witnesses))


def main(root,output):
    weights=pin(root/"BKL051-F06-pesi-contrasti-336-20261205"/"pesi.py",WEIGHTS)
    clock=pin(root/"BKL051-F06-proiezione-deriva-temporale-336-20261206"/"proietta-deriva.py",CLOCK)
    old=json.loads(pin(root/"BKL051-F06-contrasti-aggiustati-tempo-336-20261206"/"riscontro.json",PRIOR).read_bytes())
    engine,profile=runpy.run_path(str(weights)),runpy.run_path(str(clock))
    roster,select,core=engine["load"](root)
    results=[]
    for session in (1,2):
        connected=engine["connected"](roster,session)
        labels,cells=map(list,zip(*connected,strict=True))
        innovation,_=profile["responses"](labels,profile["synthetic_times"](roster,session))
        for initial in (False,True):
            reference,=[r for r in old["sessions"] if (r["session"],r["firstBlockIndicator"])==(session,initial)]
            assert reference["variants"]["allElapsedTerms"]["estimable"]==8
            regular=engine["weigh"](connected,initial,[],select,core)
            def adjusted(seq,ref,first):
                x=select["design"](seq,ref,first)
                return [row+[innovation[e][i] for e in TIME] for i,row in enumerate(x)]
            modes={"unadjusted":select,"threeTimeTerms":dict(select,design=adjusted)}
            report={}
            for name,selection in modes.items():
                rows=selection["design"](cells,core["CELLS"],initial)
                rows=[row+[int(i>=20)] for i,row in enumerate(rows)]
                report[name]=analyze(connected,initial,selection,core,engine,regular,rows)
            assert report["unadjusted"]["residualDfFull"]==reference["baselineDf"]
            assert report["threeTimeTerms"]["residualDfFull"]==reference["variants"]["allElapsedTerms"]["residualDf"]
            results.append(dict(session=session,firstBlockIndicator=initial,models=report))
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL051_F06_CONTRAST_TIME_ADJUSTMENT_EXCLUSIONS_336_V1",
                   "frozenRosterSha256":engine["ROSTER_PIN"],"priorAdjustmentSha256":PRIOR,
                   "physicalAcquisitionRead":False,"usesSyntheticClock":True,"productionQualified":False,
                   "frozenAcquisitionDesignModified":False,"sessions":results},
                  f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
