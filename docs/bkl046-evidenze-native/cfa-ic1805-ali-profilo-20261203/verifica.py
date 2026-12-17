"""Measure IC 1805 stellar wings on identical support and frozen matched-radius kernels."""
from hashlib import sha256
import json
from pathlib import Path
import sys

CODE="b5c440a116b84fac9acaa294ba7bcd6eb250957ff5a032954e03ad29c0351814"
BASELINE="b0a7b9c3ffdd72d8127c6d741243791275083ccc0d811885a1711c90b96c76e4"
OUTER=8


def require(ok,label):
    if not ok:
        raise ValueError(label)


def read(path,pin):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==pin,"PIN:"+path.name)
    return raw


def compare(args,output):
    root=args[0]
    source=root/"match_heart_radius.py"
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
             "method":("drop1Matched","drop07Matched")[method],"pixelsByMask":counts}
        rows.append(row)
        if any(kept<p["coverageMin"]*int(all_pixels.sum())
               for kept,all_pixels in zip(counts,regions,strict=True)):
            row["status"]="INCOMPLETE_WING_OR_BACKGROUND_SUPPORT"
            return
        core,shell,ring=used
        pixels=core|shell

        def design(mask):
            return np.column_stack((np.ones(int(mask.sum())),xx[mask],yy[mask]))

        measures=[]
        for image in (drop,bilinear):
            coefficients,_,rank,_=np.linalg.lstsq(design(ring),image[ring],rcond=None)
            require(rank==3,"ANNULUS_FIT_RANK")
            plane=coefficients[0]+coefficients[1]*xx+coefficients[2]*yy
            constant=image-np.median(image[ring])
            residuals=(constant,image-plane,np.maximum(constant,0))
            image_results=[]
            for residual in residuals:
                total=float(residual[pixels].sum())
                if not total>0:
                    row["status"]="NONPOSITIVE_APERTURE"
                    return
                image_results.append(float(residual[shell].sum())/total)
            measures.append(image_results)
        row["status"]="MEASURED"
        row["dropWingFraction"]=measures[0]
        row["bilinearWingFraction"]=measures[1]
        row["dropMinusBilinear"]=[a-b for a,b in zip(*measures,strict=True)]

    scope["wings"]=wings
    old=sys.argv
    try:
        sys.argv=[str(value) for value in (source,*args,output)]
        exec(compile(body,str(source),"exec"),scope)
    finally:
        sys.argv=old
    require(json.loads(json.dumps(scope["report"]))==reference,"FROZEN_REPLAY_DIFFERS")
    np=scope["np"]
    summary=[]
    for group in sorted({(x["parity"],x["calibration"],x["method"]) for x in rows}):
        matched=[x for x in rows if (x["parity"],x["calibration"],x["method"])==group]
        accepted=[x for x in matched if x["status"]=="MEASURED"]
        summary.append({"parity":group[0],"calibration":group[1],"method":group[2],
             "expected":len(matched),"measured":len(accepted),"absoluteDifferenceP90Points":(
                 (100*np.quantile(np.abs([x["dropMinusBilinear"] for x in accepted]),.9,axis=0)).tolist()
                 if accepted else None)})
    report={"schema":"BKL046_IC1805_MATCHED_RADIUS_PSF_WINGS_V1","baselineReproduced":True,
            "originalKernelWidthsFrozen":True,"measurements":["signedMedianSky","signedPlaneSky","positiveClippedMedianSky"],
            "shell":"6 < radius <= 8 native pixels","totalRadius":OUTER,"annulus":"9 to 13 native pixels",
            "rows":rows,"summary":summary,"nativeExecutions":0,"scientificClosures":0}
    with output.open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    args=[Path(x) for x in sys.argv[1:]]
    compare(args[:-1],args[-1])

