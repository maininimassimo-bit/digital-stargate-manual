from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path,expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"Different source {path.name}")
    return data


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    prior=archive/"BKL046-30Dor-DeMCELS-continuo-appaiato-20261203"
    loader=prior/"confronta.py"
    source=pinned(loader,"00f7eeb7bec707f21f04ad6f4e0e53024c37161712495910ce6c37d46c6a6b20").decode()
    front,found,_=source.partition("    results=[]")
    if not found:
        raise ValueError("Missing mask loader boundary")
    ns={"__file__":str(loader)}
    args=sys.argv
    try:
        sys.argv=[str(loader),str(directory),str(runtime),str(support),str(archive)]
        exec(compile(front+"    return locals()\n",str(loader),"exec"),ns)
        loaded=ns["main"]()
    finally:
        sys.argv=args
    np,rad,clear,flags=(loaded[k] for k in ("np","rad","clear","flags"))
    tiles,pc_names=(loaded[k] for k in ("tiles","pc_names"))
    raw_maps,obs,sky=(loaded[k] for k in ("raw_maps","observations","sky"))
    from astropy.io import fits
    from astropy.wcs import WCS

    acquisition=(directory/"sii-acquisizione.json").read_bytes()
    sulfur={}
    for item in json.loads(acquisition):
        file=directory/item["file"]
        pinned(file,item["sha256"])
        with fits.open(file,memmap=True) as hdus:
            im=hdus[0]
            if not im.header["FILTER"].startswith("N673"):
                raise ValueError("Unexpected sulfur band")
            x,y=WCS(im.header).celestial.world_to_pixel(sky)
            valid=np.isfinite(x)&np.isfinite(y)
            ix=np.rint(np.where(valid,x,-1)).astype(int)
            iy=np.rint(np.where(valid,y,-1)).astype(int)
            jj=np.flatnonzero(valid&(ix>=0)&(iy>=0)&(ix<im.shape[1])&(iy<im.shape[0]))
            data=np.full(len(sky),np.nan)
            data[jj]=im.data[iy[jj],ix[jj]]
            sulfur[item["tile"],item["mode"]]=data
    truth=json.loads(pinned(prior/"riscontro.json","c13b833137be31c4f46f3bce1198c2e7742e07d29b438646ebb4ef678e8001c4"))
    rows=[]
    for case in truth["rows"]:
        a,c=case["pair"]
        ap,off=rad<=case["radius"],(rad>=6)&(rad<=8)
        names=(*pc_names,*tiles,*case["wfc3"])
        base=clear&(flags[a]|flags[c])&np.logical_and.reduce([np.isfinite(obs[name]) for name in names])
        base&=np.logical_and.reduce([np.isfinite(v) for v in raw_maps.values()])
        frac=lambda mask:[float((m&mask).sum()/m.sum()) for m in (ap,off)]
        if frac(base)!=case["support"]:
            raise ValueError("Earlier product masks differ")
        common=base&np.logical_and.reduce([np.isfinite(v) for v in sulfur.values()])
        covers=frac(common)
        row=dict(pair=case["pair"],radius=case["radius"],wfc3=case["wfc3"],support=covers,
                 sameSupport=covers==case["support"],passes=min(covers)>=.5)
        if row["passes"]:
            on,ring=ap&common,off&common
            def score(v):
                return float(np.mean(v[on])-np.median(v[ring]))
            terms={}
            for tile in tiles:
                published=score(obs[tile])
                if row["sameSupport"] and not np.isclose(published,case["products"][tile]["continuumSubtracted"]["medianRing"],
                                                         rtol=0.,atol=1e-10):
                    raise ValueError("Earlier published tile differs")
                ha=raw_maps[tile,"N662"]
                r=raw_maps[tile,"r"]
                comparison={"rawN662":score(ha),"rUnit":score(ha-r)}
                for mode in ("N673.t060","N673.t400"):
                    sii=sulfur[tile,mode]
                    continuum=(1480*r-160*ha-100*sii)/(1480-160-100)
                    comparison[mode]=score(ha-continuum)
                terms[tile]=dict(published=published,models=comparison,
                                 absError={method:abs(value-published) for method,value in comparison.items()})
            row["results"]=terms
        rows.append(row)
    result=dict(schema="BKL046_30DOR_DEMCELS_CONTINUUM_EQ6_V1",acquisitionSha256=sha256(acquisition).hexdigest(),
                rows=rows,nominalWidthsAngstrom={"r":1480,"N662":160,"N673":100},
                exposureMixQualified=False,psfMatchingPerformed=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    eligible=[r for r in rows if r["passes"]]
    print("qualified",len(eligible),"sameSupport",sum(r["sameSupport"] for r in eligible))
    for tile in tiles:
        for method in ("rawN662","rUnit","N673.t060","N673.t400"):
            products=[r["results"][tile] for r in eligible]
            values=[p["models"][method] for p in products]
            print(tile,method,sum(np.sign(v)==np.sign(p["published"]) for v,p in zip(values,products)),len(values),
                  float(np.median([p["absError"][method] for p in products])),min(values),max(values))


if __name__=="__main__":
    main()
