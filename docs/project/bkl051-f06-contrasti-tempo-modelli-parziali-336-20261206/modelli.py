"""Compare partial drift models for the same F06 response-loss scenarios."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys

ENGINE="19d1dcb81b072ff4633bca253b4c2b3654131e29c3f284f4cd997bad003999c3"
PRIOR="05058520f071c1af1ffbec70da728fb147e955e9ebe423e6baa0ad16839cc67b"
MODES={
    "elapsedLinear":(0,),
    "elapsedLinearAndQuadratic":(0,1),
    "withinBlockQuadratic":(2,),
}


def pinned(path,digest):
    assert sha256(path.read_bytes()).hexdigest()==digest,path
    return path


def multipliers(q,positions,w):
    rhs=[-w[i] for i in positions]
    a=[[q[i][j] for j in positions] for i in positions]
    if len(positions)==2:
        (x,y),(_,z)=a
        den=x*z-y*y
        assert den>=0
        if den:
            return [(z*rhs[0]-y*rhs[1])/den,(x*rhs[1]-y*rhs[0])/den]
    beta=[F(0)]*len(positions)
    for i,row in enumerate(a):
        if row[i]:
            beta[i]=rhs[i]/row[i]
            break
    if [sum(v*b for v,b in zip(row,beta,strict=True)) for row in a]==rhs:
        return beta
    return None


def residuals(core,labels,full,rows,signals,selected):
    q,_=core["residual_covariance"](rows,core["solver"])
    dot=core["dot"]
    simulated={kind:[dot(row,v) for row in q] for kind,v in signals.items()}
    terms={key:[F(item["weights"][b]) for b in labels] for key,item in full["terms"].items() if item["estimable"]}
    complete={key:{kind:dot(v,weights) for kind,v in signals.items()} for key,weights in terms.items()}
    assert all(complete[key][name]==0 for key in terms for name in selected)
    report=[]
    for count in (1,2):
        peak={k:F(0) for k in signals}
        checked=0
        for positions in combinations(range(len(labels)),count):
            for name,w in terms.items():
                beta=multipliers(q,positions,w)
                if beta is None:
                    continue
                checked+=1
                for kind in signals:
                    correction=dot(beta,[simulated[kind][i] for i in positions])
                    observed=complete[name][kind]+correction
                    if kind in selected:
                        assert observed==0
                    peak[kind]=max(peak[kind],abs(observed))
        report.append(dict(exclusions=count,estimableContrastCases=checked,
                           largestAbsoluteRemainingProjection={k:float(v) for k,v in peak.items()}))
    return report


def main(root,output):
    folder=root/"BKL051-F06-contrasti-tempo-esclusioni-336-20261206"
    old=json.loads(pinned(folder/"riscontro.json",PRIOR).read_bytes())
    engine=runpy.run_path(str(pinned(folder/"esclusioni.py",ENGINE)))
    temporal=runpy.run_path(str(pinned(root/"BKL051-F06-proiezione-deriva-temporale-336-20261206"/"proietta-deriva.py",engine["CLOCK"])))
    weights=runpy.run_path(str(pinned(root/"BKL051-F06-pesi-contrasti-336-20261205"/"pesi.py",engine["WEIGHTS"])))
    roster,select,core=weights["load"](root)
    results=[]
    for session in (1,2):
        connected=weights["connected"](roster,session)
        labels,cells=map(list,zip(*connected,strict=True))
        signals,_=temporal["responses"](labels,temporal["synthetic_times"](roster,session))
        signals={name:signals[name] for name in engine["TIME"]}
        for initial in (False,True):
            regular=weights["weigh"](connected,initial,[],select,core)
            case,=[item for item in old["sessions"] if (item["session"],item["firstBlockIndicator"])==(session,initial)]
            output_by_mode={}
            for name,indices in MODES.items():
                kind=[engine["TIME"][i] for i in indices]
                def design(seq,ref,first):
                    return [row+[signals[t][i] for t in kind]
                            for i,row in enumerate(select["design"](seq,ref,first))]
                selection=dict(select,design=design)
                rows=[row+[int(i>=20)] for i,row in enumerate(design(cells,core["CELLS"],initial))]
                verdict=engine["analyze"](connected,initial,selection,core,weights,regular,rows)
                complete=weights["weigh"](connected,initial,[],selection,core)
                evidence=residuals(dict(engine,solver=core["solve"]),labels,complete,rows,signals,kind)
                for a,b in zip(verdict["cases"],evidence,strict=True):
                    assert 8*a["scenarios"]-a["totalLostContrasts"]==b["estimableContrastCases"]
                output_by_mode[name]=dict(added=kind,varianceAndEstimability=verdict,leakage=evidence)
            results.append(dict(session=session,firstBlockIndicator=initial,variants=output_by_mode,
                                priorUnadjusted=case["models"]["unadjusted"],priorAllTerms=case["models"]["threeTimeTerms"]))
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL051_F06_CONTRAST_TIME_PARTIAL_MODELS_EXCLUSIONS_V1",
                   "frozenRosterSha256":weights["ROSTER_PIN"],"priorExclusionsSha256":PRIOR,
                   "physicalAcquisitionRead":False,"usesSyntheticClock":True,"productionQualified":False,
                   "frozenAcquisitionDesignModified":False,"sessions":results},f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
