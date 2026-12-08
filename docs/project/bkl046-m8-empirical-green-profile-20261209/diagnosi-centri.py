"""Compare registered and core-moment centers without using the verification wings."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

PIN="2e256f0adc3204d498191179f82066829612dcec71c783fdd751a1b7ebf73c21"
ENGINE="d94fe6df9735eb350e7e07a5eb7239eb8569e8cdd3e528861fc1d108da72fd4a"


def read_exact(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def shift(np, x, y, r, residual, valid_green, rim, options):
    noise=np.median(abs(residual[rim]-np.median(residual[rim])))
    base=valid_green&(r<=options["originalCoreBound"])
    if not base.any() or noise<=0:
        return None
    if np.max(residual[base])/noise<options["minPeakToBackgroundMad"]:
        return None
    dx=dy=0.
    for _ in range(options["coreIterations"]):
        take=base&(np.hypot(x-dx,y-dy)<=options["localCoreRadius"])&(residual>0)
        if take.sum()<options["minPositiveSamples"]:
            return None
        values=residual[take]
        weight=np.minimum(values,np.median(values)*options["positiveWeightCapMedianFactor"])
        dx=float(np.average(x[take],weights=weight))
        dy=float(np.average(y[take],weights=weight))
    if np.hypot(dx,dy)>options["maxShift"]:
        return None
    return dx,dy


def main(driver,archive,output):
    root=Path(__file__).parent
    options=json.loads(read_exact(root/"protocollo-centri.json",PIN))
    read_exact(root/"protocollo.json",options["parentProtocolSha256"])
    read_exact(root/"profilo.json",options["firstReportSha256"])
    engine=root/"stima.py"
    source=read_exact(engine,ENGINE).decode()
    flags={
        "    validation=[]":"    validation=[]\n    shifts=[]",
        "            if row[\"half\"]==training[\"half\"] and parity==training[\"starHashParity\"]:":"""            moved=shift(np,x,y,r,background,green&valid,rim,options)
            if moved is None:
                excluded.append([key,position+1,"CENTROID_CORE_SELECTION"])
                continue
            fixed_r=np.hypot(x-moved[0],y-moved[1])
            candidate=(r,fixed_r)
            if row["half"]==training["half"]:
                if any(background[(coord<=training["normalizeAperture"])&green&valid].sum()<=0
                       for coord in candidate):
                    excluded.append([key,position+1,"PAIRED_TRAINING_APERTURE"])
                    continue
            else:
                checks=[(green&valid&(coord<=check["coreFitRadius"]),
                         green&valid&(coord>check["coreFitRadius"])&(coord<=check["validationOuterRadius"]))
                        for coord in candidate]
                if any(min(core.sum(),wing.sum())<check["minPerStampValidation"] or background[core].sum()<=0
                       for core,wing in checks):
                    excluded.append([key,position+1,"PAIRED_VALIDATION_APERTURE"])
                    continue
            shifts.append([key,position+1,float(np.hypot(*moved))])
            if recentered:
                x,y,r=x-moved[0],y-moved[1],fixed_r
            norm=(r<=training["normalizeAperture"])&green
            if row["half"]==training["half"] and parity==training["starHashParity"]:""",
        '        raise ValueError("Insufficient independent training samples in at least one annulus")':
            '''        return dict(status="INSUFFICIENT_TRAINING_SUPPORT",binCounts=counts,
                    requiredPerBin=training["minPerBin"],trainAssociations=len(training_used),
                    candidateValidation=len(validation),acceptedShifts=shifts,exclusions=excluded)''',
        "                exclusions=excluded,validation=details,summary=summary)":
            "                exclusions=excluded,validation=details,summary=summary,acceptedShifts=shifts)",
    }
    for old,new in flags.items():
        if source.count(old)!=1:
            raise ValueError("Frozen fit implementation differs")
        source=source.replace(old,new)
    arms={}
    with tempfile.TemporaryDirectory(prefix="diagnosi-",dir=root) as folder:
        for centered in (False,True):
            arm="recentered" if centered else "archived"
            env={"__name__":"fixed_engine","__file__":str(engine),"shift":shift,
                 "options":options,"recentered":centered}
            exec(compile(source,str(engine),"exec"),env)
            result=Path(folder)/(arm+".json")
            env["main"](driver,archive,result)
            arms[arm]=json.loads(result.read_bytes())
    original,fitted=arms["archived"],arms["recentered"]
    fields=["acceptedShifts","exclusions"]
    if "validation" in original and "validation" in fitted:
        fields+=["trainedStars","trainedFrames","fitAssociations","validationStars","validationFrames"]
    for field in fields:
        if original[field]!=fitted[field]:
            raise ValueError(f"Nonpaired comparison: {field}")
    if "validation" in original and "validation" in fitted and [(x["star"],x["frame"]) for x in original["validation"]] != [
            (x["star"],x["frame"]) for x in fitted["validation"]]:
        raise ValueError("Validation rows differ")
    record=dict(schema="BKL046_EMPIRICAL_GREEN_CENTROID_DIAGNOSTIC_RESULT_V1",protocolSha256=PIN,
                nativeExecutions=0,scientificClosures=0,arms=arms)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(record,out,indent=2,sort_keys=True,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
