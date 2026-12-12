"""Transport a measured background between the two raw exposure halves on fixed CFA masks."""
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
MODELS=("localTargetMedian","directOtherHalf","pairedAnnulusShift")


def read(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def run(field,args,output):
    name,source_pin,report_pin=FIELDS[field]
    root=args[0]
    source=root/name
    reference=json.loads(read(root/"riscontro.json",report_pin))
    body,token,_=read(source,source_pin).decode().partition('with out.open("xb") as f:')
    assert token
    needle="        fits_by_method.append(min(sigmas,key=objective))"
    assert body.count(needle)==1
    body=body.replace(needle,"        fits_by_method.append(widths[label][m])")
    needle="                differences[m].append(shift)"
    assert body.count(needle)==1
    body=body.replace(needle,needle+"\n                compare_halves(j,c,m,label,cal_index)")
    rows=[]
    scope={"__file__":str(source),"widths":{k:r["sigmaPx"] for k,r in reference["results"].items()}}

    def compare_halves(j,c,method,parity,calibration):
        if method!=0:
            return
        np=scope["np"]
        protocol=scope["p"]
        common=scope["half_common"][j,c]
        x,y=scope["xy"][j]-scope["center_grid"][j]
        xx,yy=scope["pp"]-x,scope["qq"]-y
        radii=np.hypot(xx,yy)
        regions=(radii<=protocol["aperture"],(radii>protocol["aperture"])&(radii<=8),scope["annulus_masks"][j])
        used=tuple(region&common for region in regions)
        row=dict(star=scope["ids"][j],parity=parity,calibration=calibration,windows=[])
        rows.append(row)
        if any(kept.sum()<protocol["coverageMin"]*region.sum() for kept,region in zip(used,regions,strict=True)):
            row["status"]="INCOMPLETE_COMMON_HALF_SUPPORT"
            return
        core,wing,annulus=used
        aperture=core|wing
        stack=scope["stack"][j,c,2]
        flux=stack[:,calibration+1]
        weight=stack[:,0]
        half=np.divide(flux,weight,out=np.full_like(flux,np.nan),where=weight>protocol["weightMin"])
        assert np.isfinite(half[:,common]).all()
        row["status"]="MEASURED"
        for target in (0,1):
            values=half[target]
            other=half[1-target]
            target_level=float(np.median(values[annulus]))
            reference_level=float(np.median(other[annulus]))
            offset=float(np.median((values-other)[annulus]))
            estimates=(target_level,reference_level,reference_level+offset)
            for x0,y0 in ((-11,-11),(-11,11),(11,-11),(11,11)):
                patch=(abs(scope["pp"]-x0)<=1)&(abs(scope["qq"]-y0)<=1)
                assert patch.sum()==9 and not np.any(patch&(annulus|aperture))
                if not np.all(common[patch]):
                    continue
                truth=float(np.median(values[patch]))
                residuals={}
                for name,estimate in zip(MODELS,estimates,strict=True):
                    denominator=float((values[aperture]-estimate).sum())
                    adjusted=float((values[aperture]-truth).sum())
                    wing_shift=None
                    if min(denominator,adjusted)>0:
                        predicted=float((values[wing]-estimate).sum())/denominator
                        controlled=float((values[wing]-truth).sum())/adjusted
                        wing_shift=100*abs(predicted-controlled)
                    residuals[name]=dict(residualAdu=abs(truth-estimate),wingShiftPoints=wing_shift)
                row["windows"].append(dict(heldTemporalHalf=target,direction=[x0,y0],observations=residuals))

    scope["compare_halves"]=compare_halves
    old=sys.argv
    try:
        sys.argv=[str(value) for value in (source,*args,output)]
        exec(compile(body,str(source),"exec"),scope)
    finally:
        sys.argv=old
    assert json.loads(json.dumps(scope["report"]))==reference
    np=scope["np"]
    observed=[item["observations"] for row in rows for item in row["windows"]]
    common=[window for window in observed if all(window[name]["wingShiftPoints"] is not None for name in MODELS)]
    assert observed and common
    summary={name:dict(residualP90ADU=float(np.quantile([r[name]["residualAdu"] for r in observed],.9)),
                       wingChangeP90CommonPoints=float(np.quantile([r[name]["wingShiftPoints"] for r in common],.9)))
             for name in MODELS}
    measured=[row for row in rows if row["status"]=="MEASURED"]
    report=dict(schema="BKL046_CFA_TEMPORAL_HALF_EXTERNAL_BACKGROUND_V1",field=field,baselineReproduced=True,
                rawExposureHalvesDisjoint=True,sameSkyAcrossHalves=True,absoluteSkyTruth=False,
                calibrationMastersSharedAcrossExposureHalves=True,
                rowsTested=len(rows),rowsMeasured=len(measured),starsMeasured=len({row["star"] for row in measured}),
                heldWindows=len(observed),commonWingWindows=len(common),models=summary,rows=rows,
                nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    run(sys.argv[1],[Path(value) for value in sys.argv[2:-1]],Path(sys.argv[-1]))
