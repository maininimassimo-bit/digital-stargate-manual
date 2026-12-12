from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path, digest):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f"Different source {path.name}")
    return data


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    previous=archive/"BKL046-30Dor-MUSE-contrasto-appaiato-20261203"
    loader=previous/"confronta.py"
    source=pinned(loader,"5fa3d97c1591d0038bfae593195473ada4e627c8715bba6c2a8c5af32aab1706").decode()
    front,mark,_=source.partition("    def synthetic(profile,observer):")
    if not mark:
        raise ValueError("Original cube loader boundary missing")
    old=sys.argv
    ns={"__file__":str(loader)}
    return_fields="frozen, rad, clear, contrasts_using, planned, signals, step, sky, windows, region"
    try:
        sys.argv=[str(loader),str(directory),str(runtime),str(support),str(archive)]
        exec(compile(front+"    return "+return_fields+"\n",str(loader),"exec"),ns)
        frozen,rad,clear,images,planned,base,step,sky,windows,region=ns["main"]()
    finally:
        sys.argv=old
    np=frozen["np"]
    from astropy.io import fits
    from astropy.wcs import WCS

    c450=archive/"BKL046-30Dor-ESO-cubi-copertura-20261203"/"C450-cutout.fits"
    cutout_hash="7c13cc61bf11da7f17a5e29cde4841b17c8f9e96e2c95c2e8b1a9297941730de"
    cut=pinned(c450,cutout_hash)
    extract_start=front.index("    with fits.open(src,")
    code=front[extract_start:].replace("fits.open(src,","fits.open(c450,")
    env=dict(np=np,fits=fits,WCS=WCS,c450=c450,sky=sky,rad=rad,windows=windows,region=region,speed=299792.458)
    exec(compile("def source_slice():\n"+code+"    return signals, step\n","MUSE-C450-loader","exec"),env)
    new,new_step=env["source_slice"]()
    if step!=new_step or step<=0:
        raise ValueError("Different spectral grid steps")
    for line in base:
        a,b=base[line][0],new[line][0]
        if a.shape!=b.shape or not np.allclose(a,b,rtol=0.,atol=.01):
            raise ValueError(f"Different channel centers for {line}")
    def support_of(source):
        return np.logical_and.reduce([np.isfinite(row[1]).all(axis=0) for row in source.values()])
    a_ok,c_ok=support_of(base),support_of(new)
    old_report=json.loads(pinned(previous/"riscontro.json","65e1f0e4161597b745ee9b040c8d726292199011f7c2bb5ceff696715dfcdf86"))
    old_lookup={(row["radius"],tuple(row["wfc3"])):row for row in old_report["rows"]}
    pc_names=tuple(k for k in images if k.startswith("u5"))
    tiles=tuple(k for k in images if k.startswith("LMC_"))
    rows=[]
    field_overlap=clear.ravel()&a_ok&c_ok
    interval=rad<=8
    for earlier in planned:
        radius=earlier["radius"]
        ap,annulus=rad<=radius,(rad>=6)&interval
        for item in earlier["fullyMatched"]:
            if not item["passes"]:
                continue
            names=(*pc_names,*tiles,*item["wfc3"])
            support=clear.ravel()&np.logical_and.reduce([np.isfinite(images[name]) for name in names])
            measure=lambda mask:[float((m&mask).sum()/m.sum()) for m in (ap,annulus)]
            before=measure(support&a_ok)
            original=old_lookup[radius,tuple(item["wfc3"])]
            if before!=original["fullSupport"]:
                raise ValueError("A826 baseline not reproduced")
            union=measure(support&(a_ok|c_ok))
            rows.append(dict(radius=radius,wfc3=item["wfc3"],a826=before,c450=measure(support&c_ok),
                             union=union,overlap=measure(support&a_ok&c_ok),
                             c450Only=measure(support&c_ok&~a_ok),passes=min(union)>=.5))
    diagnostics={}
    for line,(_,data,_) in base.items():
        others=new[line][1]
        xa=np.sum(data[:,field_overlap&interval],axis=0)*step
        xc=np.sum(others[:,field_overlap&interval],axis=0)*step
        positive=(xa>0)&(xc>0)
        if not np.any(positive):
            diagnostics[line]=dict(commonPositive=0)
            continue
        ratios=xc[positive]/xa[positive]
        median=float(np.median(ratios))
        diagnostics[line]=dict(commonPositive=int(positive.sum()),ratioMedian=median,
                               ratioP10P90=np.quantile(ratios,[.10,.90]).tolist(),
                               absRelativeScatterP90=float(np.quantile(np.abs(ratios/median-1),.90)))
    result=dict(schema="BKL046_30DOR_MUSE_C450_A826_COMMON_GEOMETRY_V1",cutoutSha256=cutout_hash,
                baselineA826Reproduced=True,commonSkyPointComparisons=rows,overlapFluxDiagnostics=diagnostics,
                sameCubeUnits=True,photometricScaleQualified=False,psfMatchingPerformed=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    for radius in (3,5):
        cases=[r for r in rows if r["radius"]==radius]
        print(radius,sum(r["passes"] for r in cases),
              [[min(r["union"][i] for r in cases),max(r["union"][i] for r in cases)] for i in (0,1)])
    print(diagnostics)


if __name__=="__main__":
    main()
