"""Evaluate paired background and contamination injections on two stellar-wing replays."""
from hashlib import sha256
import json
from pathlib import Path
import sys

FIELDS={
 "IC1805":("match_heart_radius.py","b5c440a116b84fac9acaa294ba7bcd6eb250957ff5a032954e03ad29c0351814",
           "b0a7b9c3ffdd72d8127c6d741243791275083ccc0d811885a1711c90b96c76e4"),
 "M8_M20":("match_resolution.py","8f0bb81b73bcd8fa6125c402cee7255c964c2066389836f6a58d3e40c6f77719",
           "6b0af19c12ba9719eb0fb9fc5320b66fac1bbad790593559e7e49b40d96a87f3"),
}
OUTER=8


def require(ok,label):
    if not ok:
        raise ValueError(label)


def read(path,pin):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==pin,"PIN:"+path.name)
    return raw


def compare(field,args,output):
    filename,CODE,BASELINE=FIELDS[field]
    root=args[0]
    source=root/filename
    reference=json.loads(read(root/"riscontro.json",BASELINE))
    body,token,_=read(source,CODE).decode().partition('with out.open("xb") as f:')
    require(bool(token),"NO_WRITE_BOUNDARY")
    needle="        fits_by_method.append(min(sigmas,key=objective))"
    require(body.count(needle)==1,"KERNEL_CHECKPOINT")
    body=body.replace(needle,"        fits_by_method.append(widths[label][m])")
    needle="                differences[m].append(shift)"
    require(body.count(needle)==1,"MEASURE_CHECKPOINT")
    body=body.replace(needle,needle+"\n                wings(chosen,z[j,c,2,cal_index],j,c,m,label,cal_index)")
    rows=[]
    scope={"__file__":str(source),"widths":{k:r["sigmaPx"] for k,r in reference["results"].items()}}

    def wings(drop,bilinear,j,c,method,label,cal):
        if method!=0:
            return
        np=scope["np"]
        p=scope["p"]
        common=scope["full_common"][j,c]
        x,y=scope["xy"][j]-scope["center_grid"][j]
        xx,yy=scope["pp"]-x,scope["qq"]-y
        radii=np.hypot(xx,yy)
        regions=(radii<=p["aperture"],(radii>p["aperture"])&(radii<=OUTER),scope["annulus_masks"][j])
        used=tuple(region&common for region in regions)
        counts=[int(part.sum()) for part in used]
        row={"star":scope["ids"][j],"parity":label,"calibration":cal,
             "interpolator":"bilinearByParity","pixelsByMask":counts}
        rows.append(row)
        if any(kept<p["coverageMin"]*int(all_pixels.sum())
               for kept,all_pixels in zip(counts,regions,strict=True)):
            row["status"]="INCOMPLETE_WING_OR_BACKGROUND_SUPPORT"
            return
        core,shell,ring=used
        pixels=core|shell

        def design(mask):
            return np.column_stack((np.ones(int(mask.sum())),xx[mask],yy[mask]))

        image=bilinear
        annulus=image[ring]
        sky_median=np.median(annulus)
        scatter=float(1.4826*np.median(np.abs(annulus-sky_median)))
        if not scatter>0:
            row["status"]="ZERO_BACKGROUND_SCATTER"
            return
        gradient=scatter*(2*xx+yy)/13
        trim=len(annulus)//10
        require(trim>=1,"TRIM_SUPPORT")
        methods=("median","mean","trimmedMean10","plane")

        def measure(data):
            observed=data[ring]
            ordered=np.sort(observed)
            coefficients,_,rank,_=np.linalg.lstsq(design(ring),observed,rcond=None)
            require(rank==3,"ANNULUS_FIT_RANK")
            plane=coefficients[0]+coefficients[1]*xx+coefficients[2]*yy
            offsets=(np.median(observed),np.mean(observed),np.mean(ordered[trim:-trim]),plane)
            metrics={}
            for name,estimate in zip(methods,offsets,strict=True):
                residual=data-estimate
                aperture=float(residual[pixels].sum())
                metrics[name]={"totalADU":aperture,
                    "wingFraction":float(residual[shell].sum())/aperture if aperture>0 else None}
            return metrics

        start=measure(image)
        if any(v["wingFraction"] is None for v in start.values()):
            row["status"]="NONPOSITIVE_ORIGINAL_APERTURE"
            return
        row["scenarios"]=[]
        for x0,y0 in ((-11,0),(11,0),(0,-11),(0,11)):
            radius2=(xx-x0)**2+(yy-y0)**2
            contaminant=np.where(ring&(radius2<=4),20*scatter*np.exp(-radius2/(2*.9**2)),0)
            require(np.count_nonzero(contaminant)>3 and not np.any(contaminant[pixels]),"CONTAMINANT_GEOMETRY")
            for mode,data in (("gradient",image+gradient),("contaminant",image+contaminant),
                              ("gradientPlusContaminant",image+gradient+contaminant)):
                if mode=="gradient" and row["scenarios"]:
                    continue
                after=measure(data)
                responses={}
                for name in methods:
                    base,final=start[name],after[name]
                    responses[name]={"totalRelativeChange":final["totalADU"]/base["totalADU"]-1,
                        "wingFractionChange":final["wingFraction"]-base["wingFraction"]
                            if final["wingFraction"] is not None else None}
                row["scenarios"].append({"case":mode,"center":[x0,y0] if mode!="gradient" else None,
                                         "responses":responses})
        row["skyMADScaleADU"]=scatter
        row["status"]="MEASURED"


    scope["wings"]=wings
    old=sys.argv
    try:
        sys.argv=[str(value) for value in (source,*args,output)]
        exec(compile(body,str(source),"exec"),scope)
    finally:
        sys.argv=old
    require(json.loads(json.dumps(scope["report"]))==reference,"FROZEN_REPLAY_DIFFERS")
    np=scope["np"]
    usable=[r for r in rows if r["status"]=="MEASURED"]
    methods=("median","mean","trimmedMean10","plane")
    summary={}
    for mode in ("gradient","contaminant","gradientPlusContaminant"):
        trials=[t for r in usable for t in r["scenarios"] if t["case"]==mode]
        common=[t for t in trials if all(v["wingFractionChange"] is not None for v in t["responses"].values())]
        summary[mode]={"cases":len(trials),"commonWingCases":len(common),"models":{}}
        for name in methods:
            total=[abs(x["responses"][name]["totalRelativeChange"]) for x in trials]
            wing=[abs(x["responses"][name]["wingFractionChange"]) for x in common]
            require(total and wing,"NO_COMPARABLE_INJECTIONS")
            summary[mode]["models"][name]={"totalFluxChangeP90Pct":100*float(np.quantile(total,.90)),
                "wingFractionChangeP90Points":100*float(np.quantile(wing,.90))}
    report={"schema":"BKL046_CFA_PSF_BACKGROUND_INJECTED_CONTROLS_V1","baselineReproduced":True,
            "originalKernelWidthsFrozen":True,"interpolator":"bilinearByParity",
            "injections":{"gradient":"MAD * (2*x+y)/13","contaminant":"20*MAD Gauss sigma 0.9px, <=2px from center and within annulus",
                          "trueChangeToSubtractedStellarFlux":0},
            "rows":rows,"summary":summary,"nativeExecutions":0,"scientificClosures":0}
    with output.open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    args=[Path(x) for x in sys.argv[2:]]
    compare(sys.argv[1],args[:-1],args[-1])
