"""Trace the three Omega measurements lost by both FPR-WCS replays."""
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
raw=Path(r"O:\BKL046-UVIS-F814W-omega-dq256-wcs-v2")
fpr=Path(r"O:\BKL046-UVIS-F814W-omega-FPR-v1")
modes={"archived":(fpr/"verifica-fotometria-dq-archivio.py",fpr/"riscontro-fotometria-dq-archivio.json"),
       "control":(raw/"verifica-fotometria.py",raw/"riscontro-fotometria-control.json"),
       "candidate":(raw/"verifica-fotometria.py",raw/"riscontro-fotometria-candidate.json")}

def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def key(row):
    return tuple(map(tuple,row["skyCentres"])),tuple(row["chips"])

def audit(mode, qualified):
    driver,record=modes[mode]
    exact=json.loads(record.read_bytes())
    relevant={key(row):row for row in exact["trials"] if (row["gaiaDR3"],row["long"]) in qualified}
    assert len(relevant)==len(qualified)==3
    result={}
    main=run_path(str(driver))["main"]
    pipeline=main.__globals__["pipeline"]
    dependency=pipeline["measure"].__globals__["prior"]
    compare=dependency["compare"]
    np,aperture,core,cap=(compare.__globals__[k] for k in ("np","aperture","core","cap"))

    def observe(long,short,trail):
        measured=compare(long,short,trail)
        if "skyCentres" not in measured or key(measured) not in relevant:
            return measured
        case=relevant[key(measured)]
        identity=(case["gaiaDR3"],case["long"])
        assert identity not in result and measured["status"]==case["status"]
        stamps=(long,*short)
        accepted=[np.isin(stamp["dq"],[0,64])&stamp["numeric"] for stamp in stamps]
        accepted[0]|=trail & np.isin(long["dq"],[256,320]) & long["numeric"]
        common=np.logical_and.reduce(accepted)
        assert int((common&aperture).sum())==case["included"]
        pixels={}
        for y,x in np.argwhere(aperture):
            dx,dy=int(x)-cap,int(y)-cap
            pixels[(dx,dy)]=dict(relativeXY=[dx,dy],core=bool(core[y,x]),trail=bool(trail[y,x]),
                common=bool(common[y,x]),longDQ=int(long["dq"][y,x]),longNumeric=bool(long["numeric"][y,x]),
                longGood=bool(accepted[0][y,x]),shortDQ=[int(v["dq"][y,x]) for v in short],
                shortGood=[bool(v[y,x]) for v in accepted[1:]])
        result[identity]=pixels
        return measured

    previous=sys.argv[:]
    dependency["compare"]=observe
    try:
        sys.argv=[str(driver)]+([] if mode=="archived" else [mode])+["--verify"]
        main()
    finally:
        sys.argv[:]=previous
        dependency["compare"]=compare
    assert set(result)==qualified
    return result

def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    combined=raw/"riscontro-confronto-omega.json"
    before=json.loads(combined.read_bytes())
    affected=[v for v in before["changedCases"] if v["status"]=={
        "archived":"MEASURED","control":"INSUFFICIENT_COMMON_SUPPORT","candidate":"INSUFFICIENT_COMMON_SUPPORT"}]
    targets={(r["gaiaDR3"],r["long"]) for r in affected}
    assert len(targets)==3
    captures={mode:audit(mode,targets) for mode in modes}
    cases=[]
    for ident in sorted(targets):
        av={m:captures[m][ident] for m in modes}
        assert all(len(v)==441 for v in av.values())
        joined={k:{m:v[k] for m,v in av.items()} for k in av["archived"]}
        for stamps in joined.values():
            assert len({tuple(v["shortDQ"]) for v in stamps.values()})==1
            assert len({tuple(v["shortGood"]) for v in stamps.values()})==1
            assert len({(v["longDQ"]&0xEFFF,v["core"],v["trail"],v["longNumeric"]) for v in stamps.values()})==1
        states={}
        for mode, pixels in av.items():
            stats=Counter()
            for p in pixels.values():
                if p["common"]:stats["common"]+=1
                else:
                    stats["excludedCore"]+=p["core"]
                    stats["excludedTrail"]+=p["trail"]
            states[mode]=dict(stats)
        altered=[row for row in joined.values() if len({v["common"] for v in row.values()})>1]
        outcome=next(r for r in affected if (r["gaiaDR3"],r["long"])==ident)
        cases.append(dict(gaiaDR3=ident[0],long=ident[1],hadPassedFivePct=outcome["withinFivePct"]["archived"],
                          counts=states,changedCommonPixels=altered))
    doc=dict(replayIdentityVerified=True,registeredComparisonSha256=digest(combined),
        reportSha256={k:digest(v[1]) for k,v in modes.items()},
        unchangedOtherDqBitsAndShorts=True, originalFITSChanged=False,
        cases=cases,scientificClosures=0)
    out=base/"riscontro-perdita-supporto-omega-fpr.json"
    payload=(json.dumps(doc,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if verify:
        assert out.read_bytes()==payload
    else:
        with out.open("xb") as f:f.write(payload)
    print(json.dumps([dict(id=r["gaiaDR3"],before=r["hadPassedFivePct"],counts=r["counts"],
        changedPixels=len(r["changedCommonPixels"])) for r in cases]))

if __name__=="__main__":
    main()

