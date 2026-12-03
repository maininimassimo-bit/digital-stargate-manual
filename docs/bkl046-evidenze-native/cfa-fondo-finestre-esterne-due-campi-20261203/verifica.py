"""Evaluate annulus background models on an external set of fixed stellar windows."""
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

        row["annulusPixels"]=int(ring.sum())
        row["windows"]=[]
        methods=("median","mean","trimmedMean10","plane")
        for x0,y0 in ((-11,-11),(-11,11),(11,-11),(11,11)):
            training=ring
            requested=(np.abs(scope["pp"]-x0)<=1)&(np.abs(scope["qq"]-y0)<=1)
            require(requested.sum()==9 and not np.any(requested&scope["annulus_masks"][j]),"CONTROL_WINDOW_GEOMETRY")
            held=requested&common
            if training.sum()<40 or held.sum()!=9:
                row["windows"].append({"center":[x0,y0],"status":"INCOMPLETE_CONTROL_WINDOW"})
                continue
            image=bilinear
            observed=image[training]
            ordered=np.sort(observed)
            trim=len(ordered)//10
            coefficients,_,rank,_=np.linalg.lstsq(design(training),observed,rcond=None)
            require(rank==3,"ANNULUS_FIT_RANK")
            plane=coefficients[0]+coefficients[1]*xx+coefficients[2]*yy
            offsets=(np.median(observed),np.mean(observed),np.mean(ordered[trim:-trim]),plane)
            metrics={}
            for name,estimate in zip(methods,offsets,strict=True):
                residual=image-estimate
                aperture=float(residual[pixels].sum())
                metrics[name]={"heldMedianADU":float(np.median(residual[held])),
                               "heldMedianAbsoluteADU":float(np.median(np.abs(residual[held]))),
                               "wingFraction":float(residual[shell].sum())/aperture if aperture>0 else None,
                               "medianObservedOutsideADU":float(np.median(image[held])),
                               "wingIfShiftedToOutsideMedian":float((residual[shell]-np.median(residual[held])).sum()
                                   /(aperture-np.median(residual[held])*pixels.sum()))
                                   if aperture-np.median(residual[held])*pixels.sum()>0 else None}
            row["windows"].append({"center":[x0,y0],"status":"MEASURED","training":int(training.sum()),
                                   "held":int(held.sum()),"metrics":metrics})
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
    for method in methods:
        medians,absolute,spread=[],[],[]
        for row in usable:
            folds=[q["metrics"][method] for q in row["windows"] if q["status"]=="MEASURED"]
            medians.extend(abs(v["heldMedianADU"]) for v in folds)
            absolute.extend(v["heldMedianAbsoluteADU"] for v in folds)
            shifts=[abs(v["wingIfShiftedToOutsideMedian"]-v["wingFraction"]) for v in folds
                    if v["wingFraction"] is not None and v["wingIfShiftedToOutsideMedian"] is not None]
            spread.extend(shifts)
        require(medians and spread,"INSUFFICIENT_BACKGROUND_VALIDATION")
        summary[method]={"heldWindowComparisons":len(medians),"wingComparisons":len(spread),
                         "heldAbsoluteMedianResidualP90ADU":float(np.quantile(medians,.90)),
                         "medianHeldPixelAbsoluteResidualADU":float(np.median(absolute)),
                         "skyOffsetWingChangeP90Points":100*float(np.quantile(spread,.90))}
    report={"schema":"BKL046_CFA_PSF_BACKGROUND_EXTERNAL_WINDOWS_V1","baselineReproduced":True,
            "originalKernelWidthsFrozen":True,"interpolator":"bilinearByParity",
            "masks":"four 3-by-3 windows at the fixed detector offsets (+/-11,+/-11), outside the fitted annulus",
            "rows":rows,"summary":summary,"nativeExecutions":0,"scientificClosures":0}
    with output.open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    args=[Path(x) for x in sys.argv[2:]]
    compare(sys.argv[1],args[:-1],args[-1])
