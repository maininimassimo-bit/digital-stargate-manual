"""Identify which DQ bits and centroid criteria veto WFC3/UVIS 50 s comparisons."""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
test=run_path(str(base/"verifica-carica-uvis.py"))
diagnostic=run_path(r"O:\BKL046-ACS11677-F814W-10s-v1\diagnosi-centroidi-10s.py")
prior=test["prior"]
np,fits=prior["np"],prior["fits"]
aperture,core=(prior[k] for k in ("aperture","core"))
bits=(1,2,4,8,16,32,128,256,512,1024,2048,4096,8192,16384,32768)


def examine(long,short,owned):
    stamps=[long,*short]
    all_masks=[np.isin(s["dq"],[0,64])&s["numeric"] for s in stamps]
    good_trail=owned&np.isin(long["dq"],[256,320])&long["numeric"]
    all_masks[0]|=good_trail
    common=np.logical_and.reduce(all_masks)
    excluded=aperture & ~common
    per_frame=[]
    for stamp,ok in zip(stamps,all_masks,strict=True):
        use=excluded&~ok
        q=stamp["dq"][use]
        per_frame.append(dict(excluded=int(use.sum()),
            bits={str(b):int(np.count_nonzero(q&b)) for b in bits if np.any(q&b)},
            badNumeric=int(np.count_nonzero(use&~stamp["numeric"]))))
    clear=[((s["dq"]&0xEFFF)==0)|((s["dq"]&0xEFFF)==64) for s in stamps]
    clear=[raw&s["numeric"] for raw,s in zip(clear,stamps,strict=True)]
    corrected_long=long["dq"]&0xEFFF
    clear[0]|=owned&np.isin(corrected_long,[256,320])&long["numeric"]
    optimistic=np.logical_and.reduce(clear)
    optimistic_n=int((optimistic&aperture).sum())
    restored=bool(optimistic[core].all() and optimistic[owned].all() and optimistic_n>=.97*aperture.sum())
    return dict(usable=int((common&aperture).sum()), usableIfIgnore4096=optimistic_n,
                candidateSupportIfIgnore4096=restored,perFrame=per_frame)


def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    baseline=base/"riscontro-carica-uvis-f814w.json"
    old=json.loads(baseline.read_bytes())
    cfg=old["effectiveProtocol"]
    deep=dict(cfg,anchorGmag=old["longAnchorGmag"])
    ids,vals=prior["ast"]["catalogue"](base/"gaia-uvis.csv",cfg)
    mag=vals[:,5]
    idx={str(k):i for i,k in enumerate(ids)}
    prior["extract"].__globals__["CONFIG"]=cfg
    pams={}
    for m in json.loads((base/"pam-pins.json").read_bytes()):
        pams[m["chip"]]=fits.getdata(test["load"](base/m["file"],m["sha256"]),m["hdu"])
    geo=json.loads((base/"riscontro-impronte-uvis-f814w.json").read_bytes())
    ref={r["root"]:r for r in geo["files"]}
    outputs=[]
    with ExitStack() as stack:
        tables={}
        for root in test["roots"]:
            row=ref[root]
            h=stack.enter_context(fits.open(test["load"](base/"flc"/row["leaf"],row["sha256"]),memmap=False))
            tables[root]=prior["positions"](h,vals,deep if root in test["longs"] else cfg)
            assert {str(x["chip"]):x["stats"] for x in tables[root].values()}==old["astrometry"][root]
        for row in old["trials"]:
            state=row["status"]
            if state not in ("SHORT_CENTRE_NOT_VERIFIED","INSUFFICIENT_COMMON_SUPPORT"):
                continue
            i=idx[row["gaiaDR3"]]
            roots=(row["long"],*test["shorts"])
            maps=[prior["position"](tables[r],i,mag,mag[i]) for r in roots]
            assert all(maps)
            entry=dict(source=row["gaiaDR3"],exposures=roots,originalStatus=state)
            if state=="SHORT_CENTRE_NOT_VERIFIED":
                details=[]
                for root,(ext,p,_) in zip(roots[1:],maps[1:],strict=True):
                    reason,flags=diagnostic["classify"](tables[root][ext],p,cfg)
                    details.append(dict(exposure=root,why=reason,flags=flags))
                assert any(x["why"]!="PASS" for x in details)
                outputs.append(dict(entry,shortReasons=details))
            else:
                stamps=[test["stamp"](tables[r],m,pams,r) for r,m in zip(roots,maps,strict=True)]
                assert all(s is not None for s in stamps)
                code,owned=prior["component"](stamps[0]["dq"])
                assert code is None
                m=examine(stamps[0],stamps[1:],owned)
                assert m["usable"]==row["included"]
                outputs.append(dict(entry,**m))
    centroid=Counter(v["why"] for r in outputs for v in r.get("shortReasons",[]))
    core4096=sum(any(f&4096 for f in v["flags"]) for r in outputs for v in r.get("shortReasons",[]))
    support=[r for r in outputs if "usable" in r]
    result=dict(priorTrialSha256=test["digest"](baseline),centroidReasons=centroid,shortPeaksWithDQ4096=core4096,
                supportCases=len(support),supportRestoredByRemovingOnly4096=sum(r["candidateSupportIfIgnore4096"] for r in support),
                bestRetainedPixelCount=max(r["usable"] for r in support),aperturePixels=int(aperture.sum()),
                photometryQualified=False,scientificClosures=0,details=outputs)
    data=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    out=base/"riscontro-dq-uvis-50s.json"
    if verify:
        assert out.read_bytes()==data
    else:
        with out.open("xb") as f:f.write(data)
    print(json.dumps({k:v for k,v in result.items() if k!="details"}))

if __name__=="__main__":
    main()
