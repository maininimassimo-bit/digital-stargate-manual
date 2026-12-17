from hashlib import sha256
import json
from math import sqrt, isfinite
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).parent
P335=Path("O:/BKL046-DECam-offset-g-r-v335")
P328=Path("O:/BKL046-DECam-DELVE-g-r-v328")
P327=Path("O:/BKL046-DECam-XP-g-r-v327")
P325=Path("O:/BKL046-DECam-cromatico-g-r-v325")

def require(ok, message):
    if not ok:
        raise ValueError(message)

def read(path,pin):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==pin,"Pin differs: "+str(path))
    return json.loads(raw)

def metric(values):
    require(values and all(map(isfinite,values)),"Empty or non-finite residual")
    return {"n":len(values),"median":median(values),
            "rms":sqrt(sum(x*x for x in values)/len(values)),
            "maxAbs":max(map(abs,values))}

def main(pin,out):
    plan=read(HERE/"protocollo.json",pin)
    prior=read(P335/"riscontro.json",plan["v335"])
    prior_plan=read(P335/"protocollo.json",prior["planSha256"])
    catalogue=read(P328/"riscontro.json",plan["v328"])
    photometry=read(P325/"riscontro.json",prior_plan["inputPins"]["photometry"])
    hdr=read(P327/"riscontro.json",plan["v327"])
    methods=prior_plan["estimators"]
    table={}
    headers={(p["field"],p["ccd"]):p["header"] for p in hdr["pairs"]}
    ccds={(p["field"],p["ccd"]):p for p in catalogue["pairs"]}
    for p in photometry["pairs"]:
        field,ccd=p["field"],p["ccd"]
        for band in "gr":
            header=headers[field,ccd][band]
            for star in p["stars"]:
                sid=star["sourceId"]
                previous=ccds[field,ccd]["starResults"].get(sid)
                if previous is None or band in previous["overlapBands"]:
                    continue
                q=catalogue["fields"][field]["matches"][sid]["row"]
                raw={m:star["estimators"][band][m]["instrumentalMag5"]+header["MAGZERO"]-q[f"mag_psf_{band}"]
                    for m in methods}
                require(abs(raw["fixed-0"]-previous["residual"][band])<1e-12,"DELVE regression")
                table.setdefault((field,band),[]).append({
                    "gaiaId":sid,"sourceId":q["quick_object_id"],"testExp":header["EXPNUM"],
                    "catalogExp":q[f"expnum_{band}"],"photref":header["PHOTREF"],"raw":raw})
    train=table["NGC1291","g"]
    test=table["NGC253","g"]
    ctrl=table["NGC253","r"]
    require(len(train)==27 and len(test)==len(ctrl)==9,"Frozen counts")
    for group in (train,test,ctrl):
        require(len(group)==len({(r["gaiaId"],r["testExp"]) for r in group}),"Duplicated visit")
        test_exposures={r["testExp"] for r in group}
        require(not test_exposures.intersection(r["catalogExp"] for r in group),"Catalogue exposure reused")
    for key in ("gaiaId","sourceId"):
        require({r[key] for r in train}.isdisjoint(r[key] for r in test+ctrl),"Field source overlap")
    training_exp={r[k] for r in train for k in ("testExp","catalogExp")}
    testing_exp={r[k] for r in test+ctrl for k in ("testExp","catalogExp")}
    require(training_exp.isdisjoint(testing_exp),"Cross-field exposure overlap")
    exposures=sorted({r["testExp"] for r in train})
    require(len(exposures)==3 and len({r["testExp"] for r in test})==1,"Unexpected field layout")
    outcomes=[]
    for method in methods:
        unadjusted=metric([r["raw"][method] for r in test])
        for exposure in [None]+exposures:
            calibration=[r for r in train if exposure is None or r["testExp"]==exposure]
            offset=median(r["raw"][method] for r in calibration)
            residuals=[{"gaiaId":r["gaiaId"],"raw":r["raw"][method],"adjusted":r["raw"][method]-offset} for r in test]
            transferred=metric([r["adjusted"] for r in residuals])
            outcomes.append({"estimator":method,"trainingExposure":exposure,"offset":offset,
                             "raw":unadjusted,"adjusted":transferred,
                             "worsenedCount":sum(abs(r["adjusted"])>abs(r["raw"]) for r in residuals),
                             "residuals":residuals})
    result={"schema":"BKL046_DECAM_FIELD_TRANSFER_FALSIFICATION_RESULT_V1","planSha256":pin,
            "train":train,"test":test,"unadjustedR":metric([r["raw"]["fixed-0"] for r in ctrl]),
            "crossFieldSourceAndExposureDisjoint":True,"outcomes":outcomes,
            "specificTransferFalsified":all(row["adjusted"]["rms"]>row["raw"]["rms"] for row in outcomes),
            "scientificClosures":0,"pixInsightStarted":False}
    raw=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with Path(out).open("xb") as f:
        f.write(raw)
    print(sha256(raw).hexdigest())

if __name__=="__main__":
    main(*sys.argv[1:])