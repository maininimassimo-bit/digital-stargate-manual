"""Attribute rejected 12-pixel apertures in the NGC104 three-exposure comparison."""
from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys

base=Path(__file__).resolve().parent
control=runpy.run_path(str(base/"verifica-flusso.py"))
np,fits=control["np"],control["fits"]
pinned={
    "riscontro-flusso-ngc104.json":"0e98c5b26f13c7bdc53f6644587be78b834eceab6a44f2bbfca4e9d6fccc462d",
    "riscontro-astrometria-ngc104.json":"0c34a00ba249a1ceda3e914129f3306542a6ee5606b80e40987913ffe50bebe5",
}
distance=np.hypot(*np.mgrid[-28:29,-28:29])
aperture=distance<=12
core=distance<=3


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def hash_file(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def stamp(h, point):
    frames=[h[k,point["extver"]] for k in ("SCI","ERR","DQ")]
    check(frames[0].header["CCDCHIP"]==point["chip"],point)
    x,y=np.rint(point["xy"]).astype(int)
    region=np.s_[y-28:y+29,x-28:x+29]
    z,err,dq=(np.asarray(h.section[region]) for h in frames)
    check(dq.shape==aperture.shape,point)
    invalid_numeric=~(np.isfinite(z)&np.isfinite(err)&(err>0))
    fault=np.asarray(dq,dtype=np.uint16)&np.uint16(0xffbf)
    return fault,invalid_numeric


def support(valid):
    area=valid[aperture]
    blockers=[]
    if not valid[core].all():
        blockers.append("core")
    if area.mean()<.97:
        blockers.append("aperture")
    sky=[int((valid&(distance>=a)&(distance<=b)).sum()) for a,b in ((16,22),(20,28))]
    if min(sky)<100:
        blockers.append("sky")
    return dict(validPixels=int(area.sum()),nominalPixels=len(area),skyPixels=sky,
                blockers=blockers,acceptable=not blockers)


def main():
    for name,digest in pinned.items():
        check(hash_file(base/name)==digest,name)
    report,astro=(json.loads((base/name).read_bytes()) for name in pinned)
    roots=report["roots"]
    maps={x["roots"][1]:{s["gaiaDR3"]:s for s in x["matches"]}
          for x in astro["pairedHoldout"] if x["roots"][0]==roots[0]}
    exposures=control["files"]
    counts={r:Counter() for r in roots}
    chips={r:{1:Counter(),2:Counter()} for r in roots}
    subset_counts=Counter()
    rows=[]
    with ExitStack() as stack:
        opened={}
        for root in roots:
            path=exposures[root]
            check(hash_file(path)==astro["exposures"][root]["sha256"],path)
            opened[root]=stack.enter_context(fits.open(path,memmap=False))
        for row in report["sources"]:
            if row["status"]=="EDGE":
                continue
            ident=row["id"]
            coords=[maps[roots[1]][ident]["left"],maps[roots[1]][ident]["right"],
                    maps[roots[2]][ident]["right"]]
            valid=[]
            for root,point in zip(roots,coords,strict=True):
                dq,num=stamp(opened[root],point)
                valid.append((dq==0)&~num)
                faults=dq[aperture]
                counters=dict(numericInvalid=int(num[aperture].sum()),
                              anyDqRejected=int(np.count_nonzero(faults)))
                for bit in [1<<i for i in range(16) if i!=6]:
                    count=int(np.count_nonzero(faults&bit))
                    if count:
                        counters[f"bit{bit}"]=count
                counts[root].update(counters)
                chips[root][point["chip"]].update(counters)
            aside={}
            for size in (1,2,3):
                for subset in combinations(range(3),size):
                    key="+".join(roots[i] for i in subset)
                    aside[key]=support(np.logical_and.reduce([valid[i] for i in subset]))
                    subset_counts[key]+=int(aside[key]["acceptable"])
            triple=aside["+".join(roots)]
            for item in row["measures"]:
                if item["radius"]==12:
                    check(abs(item["apertureSupport"]-triple["validPixels"]/triple["nominalPixels"])<1e-15,ident)
            rows.append(dict(gaiaDR3=ident,support=aside))
    p=len(rows)
    check(p+sum(row["status"]=="EDGE" for row in report["sources"])==report["catalogueIntersection"],
          "Mismatch source roster")
    result=dict(roots=roots,evaluated=p,sourcePins=pinned,dqApertureCountsByExposure=counts,
                dqApertureCountsByChip=chips,acceptableSupports=subset_counts,sources=rows,
                allowedDqValues=[0,64],fractionMinimum=.97,aperturePixels=12,
                fluxCompared=False,scientificClosures=0)
    data=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    output=base/"riscontro-supporto-ngc104.json"
    if sys.argv[1:]==["--verify"]:
        check(output.read_bytes()==data,"Replay differs")
    else:
        check(not sys.argv[1:],"Invalid argument")
        with output.open("xb") as stream:
            stream.write(data)
    print(json.dumps(dict(evaluated=p,dqByExposure=counts,acceptableSupports=subset_counts)))


if __name__=="__main__":
    main()
