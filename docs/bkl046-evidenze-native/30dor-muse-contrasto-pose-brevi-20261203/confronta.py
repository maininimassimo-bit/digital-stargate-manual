from hashlib import sha256
import json
from pathlib import Path
import sys


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    prior=archive/"BKL046-30Dor-MUSE-contrasto-appaiato-20261203"/"confronta.py"
    raw=prior.read_bytes()
    if sha256(raw).hexdigest()!="5fa3d97c1591d0038bfae593195473ada4e627c8715bba6c2a8c5af32aab1706":
        raise ValueError("Different pinned comparison")
    code=raw.decode()
    head,marker,tail=code.partition('    with src.open("rb") as stream:')
    if not marker:
        raise ValueError("Comparison path boundary absent")
    win=tail[tail.index("    windows="):tail.index("    with fits.open(src,")]
    extraction=tail[tail.index("    with fits.open(src,"):tail.index("    def synthetic")]
    scope={"__file__":str(prior)}
    args=sys.argv
    try:
        sys.argv=[str(prior),str(directory),str(runtime),str(support),str(archive)]
        exec(compile(head+win+"    return locals()\n",str(prior),"exec"),scope)
        state=scope["main"]()
    finally:
        sys.argv=args
    np=state["np"]
    through=state["through"]
    speeds=state["velocities"]
    rad,sky,clear=state["rad"],state["sky"],state["clear"].ravel()
    x=state["resolution"]["xx"].ravel()
    series=archive/"BKL046-30Dor-MUSE-ritagli-replica-20261203"
    manifest=(series/"acquisizione.json").read_bytes()
    if sha256(manifest).hexdigest()!="a515b5849f63efe30c099d5742453e6d931dcd6e0c16628b11c80bf98efd9e1a":
        raise ValueError("Different acquisition metadata")
    source_rows={row["label"]:row for row in json.loads(manifest)}
    env={name:state[name] for name in ("np","fits","WCS","sky","rad","windows","region","speed")}
    exec(compile("def slice_cube(src):\n"+extraction+"    return signals,step\n","MUSE-replica-extract","exec"),env)
    sources={}
    for leaf in ("A818","A785","C003","C037"):
        record=source_rows[leaf]
        path=series/record["leaf"]
        if path.stat().st_size!=record["bytes"] or sha256(path.read_bytes()).hexdigest()!=record["sha256"]:
            raise ValueError(f"Different cutout {leaf}")
        if (state["fits"].getheader(path)["PROG_ID"],state["fits"].getheader(path)["INSTRUME"])!=("60.A-9351(A)","MUSE"):
            raise ValueError("Unexpected MUSE product identity")
        sources[leaf]=env["slice_cube"](path)

    def spectrum(values,profile,observer):
        lines,step=values
        output=np.zeros(len(sky))
        for wave,residual,ratio in lines.values():
            shifted=wave*(ratio if profile!="DECam-N662" else 1.)*(1-observer/state["speed"])
            output+=step*(through(profile,shifted)@residual)
        return output

    originals=state["contrasts_using"]
    pc_names=state["pc_names"]
    tile_names=state["tile_names"]
    cases=[]
    cross_field=[]
    for a,c in (("A818","C003"),("A785","C037")):
        ar,cr=(spectrum(sources[key],"DECam-N662",0.) for key in (a,c))
        direct=clear&(rad<=8)&np.isfinite(ar)&np.isfinite(cr)&(ar>0)&(cr>0)
        if not np.any(direct):
            raise ValueError("No direct positive cube overlap")
        direction=(x>=0)
        all_ratios=cr[direct]/ar[direct]
        scales={"unit":1.}
        validation=[]
        for name,side in (("east",direction),("west",~direction)):
            train,test=direct&side,direct&~side
            if min(train.sum(),test.sum())<5:
                continue
            ratio=float(np.median(cr[train]/ar[train]))
            validation.append(dict(fitSide=name,training=int(train.sum()),heldout=int(test.sum()),
                cOverA=ratio,heldoutAbsRelativeP90=float(np.quantile(np.abs(cr[test]/ar[test]/ratio-1),.90))))
            scales[name]=1/ratio
        cross_field.append(dict(pair=[a,c],overlapCount=int(direct.sum()),
                                medianCOverA=float(np.median(all_ratios)),validation=validation))
        maps={}
        targets={name:("WFC3-UVIS2",speeds[name]) for row in state["planned"]
                 for case in row["fullyMatched"] if case["passes"] for name in case["wfc3"]}
        for name in pc_names:
            targets[name+"-PC1"]=("WFPC2-PC1",speeds[name])
            targets[name+"-WF4"]=("WFPC2-WF4",speeds[name])
        targets["DECam-N662"]=("DECam-N662",0.)
        for name,(profile,observer) in targets.items():
            maps[name]=tuple(spectrum(sources[key],profile,observer) for key in (a,c))
        for row in state["planned"]:
            ap,rim=rad<=row["radius"],(rad>=6)&(rad<=8)
            for image in row["fullyMatched"]:
                if not image["passes"]:
                    continue
                names=(*pc_names,*tile_names,*image["wfc3"])
                im={name:originals[name] for name in names}
                chosen={name:v for name,v in maps.items() if name.startswith(pc_names) or name in (*image["wfc3"],"DECam-N662")}
                common=clear&np.logical_and.reduce([np.isfinite(v) for v in im.values()])
                if [float((common&region).sum()/region.sum()) for region in (ap,rim)]!=image["support"]:
                    raise ValueError("Original common mask differs")
                mask=common&np.logical_and.reduce([np.isfinite(v)|np.isfinite(w) for v,w in chosen.values()])
                fraction=[float((mask&region).sum()/region.sum()) for region in (ap,rim)]
                record=dict(pair=[a,c],radius=row["radius"],wfc3=image["wfc3"],support=fraction,passes=min(fraction)>=.5)
                if record["passes"]:
                    aa,bb=mask&ap,mask&rim
                    def score(v):
                        return float(np.mean(v[aa])-np.median(v[bb]))
                    record["observed"]={name:score(v) for name,v in im.items()}
                    record["synthetic"]={label:{name:score(np.where(np.isfinite(v),v,w*scale))
                                               for name,(v,w) in chosen.items()}
                                         for label,scale in scales.items()}
                cases.append(record)
    result=dict(schema="BKL046_30DOR_SHORT_MUSE_APERTURE_ANNULUS_FOLD_V1",rows=cases,crossField=cross_field,
                calibratedAbsoluteFlux=False,psfMatchingPerformed=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    for item in cross_field:
        print(item)
        for radius in (3,5):
            rows=[r for r in cases if r["pair"]==item["pair"] and r["radius"]==radius]
            heads=[r for r in rows if r["passes"]]
            print(radius,len(heads),max(min(r["support"]) for r in rows))
            for mode in heads[0]["synthetic"] if heads else ():
                sign=lambda values:{name:int(np.sign(val)) for name,val in values.items()}
                print(mode,sign(heads[0]["observed"]),sign(heads[0]["synthetic"][mode]))


if __name__=="__main__":
    main()
