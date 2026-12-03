"""Separate the background level and slope for two matched-radius CFA replays."""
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
            average=image-np.mean(image[ring])
            centered=plane-np.mean(plane[ring])
            assert np.allclose((image-plane)[pixels],(average-centered)[pixels],rtol=0,atol=1e-8)
            residuals=(constant,average,image-plane)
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
        row["bilinearLevelEffect"]=measures[1][1]-measures[1][0]
        row["bilinearSlopeEffect"]=measures[1][2]-measures[1][1]
        row["dropLevelEffect"]=measures[0][1]-measures[0][0]
        row["dropSlopeEffect"]=measures[0][2]-measures[0][1]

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
    measured=[r for r in rows if r['status']=='MEASURED']
    report={
            'backgroundSensitivity':{key:{'signedMedianPoints':100*float(np.median([r[key] for r in measured])),
              'absoluteP90Points':100*float(np.quantile(np.abs([r[key] for r in measured]),.9))}
             for key in ('bilinearLevelEffect','bilinearSlopeEffect','dropLevelEffect','dropSlopeEffect')},"schema":f"BKL046_{field}_MATCHED_RADIUS_PSF_BACKGROUND_COMPONENTS_V1","baselineReproduced":True,
            "originalKernelWidthsFrozen":True,"measurements":["signedMedianSky","signedMeanSky","signedPlaneSky"],
            "shell":"6 < radius <= 8 native pixels","totalRadius":OUTER,"annulus":"9 to 13 native pixels",
            "rows":rows,"summary":summary,"nativeExecutions":0,"scientificClosures":0}
    with output.open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    args=[Path(x) for x in sys.argv[2:]]
    compare(sys.argv[1],args[:-1],args[-1])
