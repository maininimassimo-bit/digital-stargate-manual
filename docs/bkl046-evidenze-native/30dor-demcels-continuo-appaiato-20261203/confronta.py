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
    src=archive/"BKL046-30Dor-MUSE-contrasto-pose-brevi-20261203"
    loader=src/"confronta.py"
    source=pinned(loader,"85e9d5d2ae013de56d4ab28d1f8c0fcc95ad8d310c1d9e4a9ef908b3b2092443").decode()
    front,found,_=source.partition("    cases=[]")
    if not found:
        raise ValueError("Short exposure loader boundary absent")
    ns={"__file__":str(loader)}
    args=sys.argv
    try:
        sys.argv=[str(loader),str(directory),str(runtime),str(support),str(archive)]
        exec(compile(front+"    return locals()\n",str(loader),"exec"),ns)
        loaded=ns["main"]()
    finally:
        sys.argv=args
    np=loaded["np"]
    from astropy.io import fits
    from astropy.wcs import WCS

    frozen=loaded["state"]["frozen"]
    sky=loaded["sky"]
    rad,clear=loaded["rad"],loaded["clear"]
    pc_names,tiles=loaded["pc_names"],loaded["tile_names"]
    observations=loaded["originals"]
    previous=json.loads(pinned(src/"riscontro.json","51e3ba17bc2840e2e256754a0a70b19ad1c120fe24cfa4bac4a102e365dca59a"))
    cut=archive/"BKL046-30Dor-DeMCELS-continuuum-20261203"
    manifest=json.loads(pinned(cut/"ingressi.json","12c3dc64597fdc6fde23bea332d0d42268f0b60b2e8324bb3598587024c05ef4"))
    raw_maps={}
    for asset in manifest["assets"]:
        file=cut/asset["name"]
        if file.stat().st_size!=asset["bytes"]:
            raise ValueError(f"Unexpected size {file.name}")
        pinned(file,asset["sha256"])
        with fits.open(file,memmap=True) as hdus:
            if not hdus[0].header["FILTER"].startswith(asset["product"]):
                raise ValueError("Unexpected filter")
            val=hdus[0].data
            xx,yy=WCS(hdus[0].header).celestial.world_to_pixel(sky)
            valid=np.isfinite(xx)&np.isfinite(yy)
            ix=np.rint(np.where(valid,xx,-1)).astype(int)
            iy=np.rint(np.where(valid,yy,-1)).astype(int)
            ii=np.flatnonzero(valid&(ix>=0)&(iy>=0)&(ix<val.shape[1])&(iy<val.shape[0]))
            sample=np.full(len(sky),np.nan)
            sample[ii]=val[iy[ii],ix[ii]]
            raw_maps[asset["tile"],asset["product"]]=sample
    if set(raw_maps)!={(tile,mode) for tile in tiles for mode in ("N662","r")}:
        raise ValueError("Unexpected DeMCELS asset set")
    def spectrum_flags(label):
        lines,_=loaded["sources"][label]
        return np.logical_and.reduce([np.isfinite(data).all(axis=0) for _,data,_ in lines.values()])
    flags={name:spectrum_flags(name) for name in loaded["sources"]}
    results=[]
    for row in previous["rows"]:
        a,c=row["pair"]
        signals=rad<=row["radius"]
        ring=(rad>=6)&(rad<=8)
        actual={k:observations[k] for k in (*pc_names,*tiles,*row["wfc3"])}
        base=clear&(flags[a]|flags[c])&np.logical_and.reduce([np.isfinite(v) for v in actual.values()])
        def support_on(mask):
            return [float((t&mask).sum()/t.sum()) for t in (signals,ring)]
        if support_on(base)!=row["support"]:
            raise ValueError("Prior aperture mask not reproduced")
        common=base&np.logical_and.reduce([np.isfinite(v) for v in raw_maps.values()])
        coverage=support_on(common)
        entry=dict(pair=row["pair"],radius=row["radius"],wfc3=row["wfc3"],support=coverage,sameSupport=coverage==row["support"],
                   passes=min(coverage)>=.5)
        if entry["passes"]:
            on,off=signals&common,ring&common
            def summary(data):
                ms=float(np.mean(data[on]))
                return dict(medianRing=ms-float(np.median(data[off])),meanRing=ms-float(np.mean(data[off])))
            record={}
            for tile in tiles:
                maps={"N662":raw_maps[tile,"N662"],"r":raw_maps[tile,"r"],"continuumSubtracted":actual[tile],
                      "publishedDifference":raw_maps[tile,"N662"]-actual[tile]}
                report={k:summary(v) for k,v in maps.items()}
                linear=report["N662"]["meanRing"]-report["publishedDifference"]["meanRing"]
                if not np.isclose(linear,report["continuumSubtracted"]["meanRing"],rtol=0.,atol=1e-8):
                    raise ValueError("Linear contrast decomposition differs")
                if entry["sameSupport"] and not np.isclose(report["continuumSubtracted"]["medianRing"],
                                                            row["observed"][tile],rtol=1e-14,atol=1e-10):
                    raise ValueError("Published tile not reproduced")
                record[tile]=report
            entry["products"]=record
        results.append(entry)
    result=dict(schema="BKL046_30DOR_DEMCELS_CONTINUUM_ON_SHORT_MUSE_SUPPORT_V1",rows=results,
                representation="Published input versus published continuum-subtracted product",
                pixelwiseLinearDecompositionVerified=True,psfMatchingPerformed=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    eligible=[r for r in results if r["passes"]]
    print("cases",len(results), "eligible",len(eligible),"same",sum(r["sameSupport"] for r in eligible))
    for tile in tiles:
        for mode in ("N662","r","continuumSubtracted","publishedDifference"):
            for estimator in ("medianRing","meanRing"):
                v=[r["products"][tile][mode][estimator] for r in eligible]
                if v:
                    print(tile,mode,estimator,min(v),max(v),sum(x>0 for x in v),sum(x<0 for x in v))


if __name__=="__main__":
    main()
