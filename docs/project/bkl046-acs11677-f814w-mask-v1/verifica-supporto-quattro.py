"""Require identical native aperture and sky support across one long and three short frames."""
from collections import Counter
from contextlib import ExitStack
import json
from itertools import combinations
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
lab=run_path(str(base/"verifica-flusso-maschera.py"))
native,prior=lab["native"],lab["prior"]
np,fits=lab["np"],lab["fits"]
rr,aperture,core=(prior[k] for k in ("rr","aperture","core"))


def compare(stamps,owned):
    if any(s["near"] is not None and s["near"]<=12 for s in stamps):
        return dict(status="CROWDING")
    good=[np.isin(s["dq"],[0,64])&s["numeric"] for s in stamps]
    owned_good=owned & np.isin(stamps[0]["dq"],[256,320]) & stamps[0]["numeric"]
    shared=np.logical_and.reduce([good[0]|owned_good,*good[1:]])
    use=shared&aperture
    count=int(use.sum())
    result=dict(included=count,aperturePixels=int(aperture.sum()),
                centers=[s["centre"] for s in stamps],chips=[s["chip"] for s in stamps])
    if not shared[core].all() or not shared[owned].all() or count<.97*aperture.sum():
        return dict(result,status="INSUFFICIENT_COMMON_SUPPORT")
    if any(np.any((s["dq"][aperture]&(256|2048))!=0) for s in stamps[1:]):
        return dict(result,status="SHORT_REFERENCE_SATURATED")
    comparisons=[]
    for lo,hi in prior["annuli"]:
        sky=np.logical_and.reduce(good)&(rr>=lo)&(rr<=hi)
        if sky.sum()<100:
            return dict(result,status="INSUFFICIENT_COMMON_SKY")
        rates=[float((s["values"][use]-np.median(s["values"][sky])).sum()) for s in stamps]
        if min(rates)<=0:
            return dict(result,status="NONPOSITIVE_SIGNAL")
        short_errors=[200*(b-a)/(a+b) for a,b in combinations(rates[1:],2)]
        long_errors=[100*(rates[0]/s-1) for s in rates[1:]]
        comparisons.append(dict(annulus=[lo,hi], sharedSky=int(sky.sum()), rates=rates,
                                shortPairPct=short_errors, longToShortPct=long_errors))
    verdict=all(abs(e)<=5 for q in comparisons for e in q["shortPairPct"]+q["longToShortPct"])
    return dict(result,status="WITHIN_FIVE_PCT" if verdict else "OUTSIDE_FIVE_PCT",annuli=comparisons)


def main():
    args=sys.argv[1:]
    assert len(args)==len(set(args)) and set(args)<={"--diagnostic","--verify"}
    diag="--diagnostic" in args
    prefix="riscontro-flusso-4096-diagnostico" if diag else "riscontro-flusso-maschera"
    triangles_file=base/f"{prefix}-tre-brevi.json"
    triangles=lab["read_json"](triangles_file)
    candidate_pairs=[(r["source"],r["long"],e["shorts"]) for r in triangles["comparisons"]
                     for e in r["testedTriples"] if e["allPairsPass"]]
    fits_roots={r for _,d,ss in candidate_pairs for r in (d,*ss)}
    baseline=lab["read_json"](lab["old_result"])
    cfg=baseline["effectiveProtocol"]
    deep_cfg=dict(cfg,anchorGmag=baseline["longAnchorGmag"])
    ids,values=prior["ast"]["catalogue"](native["historical"]/"gaia-47tuc.csv",cfg)
    mag=values[:,5]
    prior["extract"].__globals__["CONFIG"]=cfg
    idx={str(s):i for i,s in enumerate(ids)}
    hashes=lab["read_json"](prior["pam_base"]/"protocollo.json")["files"]
    pams={}
    for chip in (1,2):
        p=prior["pam_base"]/f"wfc{chip}_newpam.fits"
        pams[chip]=fits.getdata(native["load"](p,hashes[p.name]))
    masks=None if diag else lab["read_json"](base/"esito-guest.json")["manifest"]
    results=[]
    with ExitStack() as stack:
        tables={}
        for root in sorted(fits_roots):
            meta=native["files"][root]
            folder=native["historical"] if root in native["longs"] else lab["short_source"]
            p=native["load"](folder/"flc"/meta["file"],meta["sha256"])
            h=stack.enter_context(fits.open(p,memmap=False))
            rows=prior["positions"](h,values,deep_cfg if root in native["longs"] else cfg)
            assert {str(r["chip"]):r["stats"] for r in rows.values()}==baseline["astrometry"][root]
            if root in native["shorts"]:
                rows,_=lab["replace_4096"](rows,root,h,masks)
            tables[root]=rows
        for star,long,shorts in candidate_pairs:
            i=idx[star]
            stamps=[]
            for root in (long,*shorts):
                m=prior["position"](tables[root],i,mag,mag[i])
                assert m is not None
                result=native["stamp"](tables[root],m,pams,root)
                assert result is not None
                stamps.append(result)
            code,owned=prior["component"](stamps[0]["dq"])
            assert code is None
            results.append(dict(source=star,long=long,shorts=shorts,**compare(stamps,owned)))
    counts=Counter(r["status"] for r in results)
    report=dict(inputTrianglesSha256=native["digest"](triangles_file), optimisticMaskRemoval=diag,
                statuses=counts, candidates=len(results),
                distinctPassingSources=len({r["source"] for r in results if r["status"]=="WITHIN_FIVE_PCT"}),
                fullyCommonSupport=True,scientificClosures=0, trials=results)
    data=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    p=base/f"{prefix}-supporto-quattro.json"
    if "--verify" in args:
        assert p.read_bytes()==data
    else:
        with p.open("xb") as f:f.write(data)
    print(json.dumps({k:v for k,v in report.items() if k!="trials"}))

if __name__=="__main__":
    main()
