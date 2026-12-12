"""Test whether a measured spatial flat change predicts another disjoint pair."""
import ast
from fractions import Fraction
from hashlib import sha256
from itertools import permutations
import json
from math import sqrt
from pathlib import Path
import sys

ENGINE="01229dd20a1a8735631659f489433f61186f56158376e4a534b2d733773c614e"
EARLIER="a1206679b4961eb2a7f4c0081f5464ac8dadbd33b910300243993971a0494801"


def check(path,digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest,path
    return raw


def fit(x,y):
    norm_x=sum(v*v for v in x)
    norm_y=sum(v*v for v in y)
    dot=sum(a*b for a,b in zip(x,y,strict=True))
    err=norm_x+norm_y-2*dot
    assert min(norm_x,norm_y)>0 and err>=0
    return {
        "profileRmsPpm":[1e6*sqrt(float(v/len(x))) for v in (norm_x,norm_y)],
        "transferResidualRmsPpm":1e6*sqrt(float(err/len(x))),
        "cosine":float(dot)/sqrt(float(norm_x*norm_y)),
        "improvesPredictionInEachDirection":[err<norm_y,err<norm_x],
    }
    

def run(work,output):
    folder=work/"BKL051-F06-profilo-luce-inviluppo-dark-20261205"
    prior=json.loads(check(folder/"riscontro-a.json",EARLIER))
    engine=folder/"verifica.py"
    tree=ast.parse(check(engine,ENGINE))
    selected=[]
    for node in tree.body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="groups" for t in node.targets):
            break
        selected.append(node)
    else:
        raise ValueError("Frozen setup boundary missing")
    scope={"__file__":str(engine)}
    exec(compile(ast.Module(selected,type_ignores=[]),"frozen-envelope","exec"),scope)
    np,dark,reader=(scope[k] for k in ("np","dark","reader"))
    sums,deviations=(scope[k] for k in ("sums","deviations"))
    setup=scope["scope"]
    historical={r["filter"]:r for r in setup["dark_evidence"]["byFilter"]}
    combinations=tuple(permutations(range(5),4))
    assert len(combinations)==120 and all(len(set(q))==4 for q in combinations)
    diagnostics=[]
    observed_flats,observed_darks=set(),set()
    for group in setup["flat_evidence"]["byFilter"]:
        label=group["filter"]
        selected=sorted((r for r in setup["pool"] if setup["Decimal"](r["keywords"]["EXPTIME"][0])
                          ==setup["Decimal"](str(group["septemberExposureSeconds"]))),
                         key=lambda r:r["keywords"]["DATE-OBS"][0])
        assert len(selected)==5
        shadows=[]
        for row,receipt in zip(selected,historical[label]["sourceFrames"],strict=True):
            image,digest=dark["decode"](row,np)
            assert digest==receipt["sha256"] and digest not in observed_darks
            observed_darks.add(digest)
            shadows.append(sums(image))
            del image
        checked_flats=[]
        pairs=[tuple(p["pair"]) for p in group["septemberPairs"]]
        bounds=[r for r in prior["flatPairs"] if r["filter"]==label]
        assert [tuple(p["flatPair"]) for p in bounds]==pairs
        for keys in pairs:
            tiles=[]
            for key in keys:
                ref=setup["refs"][key]
                assert key not in observed_flats and scope["previous"]["flatSha256"][key]==ref["sha256"]
                observed_flats.add(key)
                path=work.joinpath(*setup["PureWindowsPath"](ref["path"]).relative_to(setup["source_prefix"]).parts)
                tiles.append(sums(reader["pixels"](np,ref,{**ref,"path":path})))
            checked_flats.append(tiles)
        for idx,(a,b) in enumerate(((0,1),(2,3))):
            nominal=deviations(*checked_flats[idx],shadows[a],shadows[b])
            reference=scope["priors"][pairs[idx]]["tilePpm"]
            assert max(abs(1e6*float(x)-y) for x,y in zip(nominal,reference,strict=True))<1e-8
        assignments=[]
        for a,b,c,d in combinations:
            v1=deviations(*checked_flats[0],shadows[a],shadows[b])
            v2=deviations(*checked_flats[1],shadows[c],shadows[d])
            assignments.append(dict(assignment=[a+1,b+1,c+1,d+1],**fit(v1,v2)))
        assert assignments[0]["assignment"]==[1,2,3,4]
        directions=[sum(q["improvesPredictionInEachDirection"][i] for q in assignments) for i in (0,1)]
        diagnostics.append(dict(filter=label,exposureSeconds=group["septemberExposureSeconds"],pairs=pairs,
            matches120Assignments=len(assignments),improvedTransferDirectionCounts=directions,
            improvesBothDirections=sum(all(q["improvesPredictionInEachDirection"]) for q in assignments),
            nominal=assignments[0],cosineRange=[min(q["cosine"] for q in assignments),max(q["cosine"] for q in assignments)],
            assignments=assignments))
    assert len(observed_flats)==16 and len(observed_darks)==20
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump({"schema":"BKL051_F06_M51_DISJOINT_PAIR_SPATIAL_TRANSFER_V1",
                   "frozenReadingEngineSha256":ENGINE,"priorDarkEnvelopeSha256":EARLIER,
                   "observedFlatFiles":len(observed_flats),"observedDarkFiles":len(observed_darks),
                   "observedPairsPerFilter":2,"usesSharedDarkWithinEachAssignment":False,
                   "alternativesAreIndependentExperiments":False,"physicalMonitorUsed":False,
                   "productionQualified":False,"pixInsightStarted":False,"byFilter":diagnostics},
                  f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
