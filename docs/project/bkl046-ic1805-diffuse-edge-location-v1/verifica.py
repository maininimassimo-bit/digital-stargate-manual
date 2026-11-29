from hashlib import sha256
from math import cos, sin, radians
from pathlib import Path
from runpy import run_path
import json
import sys

base=Path(__file__).resolve().parent
source=Path(r"O:\BKL046-IC1805-fondo-riferimento-v1")
transfer=Path(r"O:\BKL046-M8-M20-fondo-posizione-v1")
capsule=Path(r"O:\BKL046-IC1805-fondo-differenziale-v1\BKL046-IC1805-fondo-differenziale.zip")
def digest(raw):
    return sha256(raw).hexdigest()

def pinned(path,pin):
    data=path.read_bytes()
    assert digest(data)==pin,path
    return data

def main():
    assert len(sys.argv)>=2 and sys.argv[2:] in ([],["--verify"])
    verify=bool(sys.argv[2:])
    vc=Path(sys.argv[1])
    p_raw=pinned(base/"protocollo.json",(base/"protocollo.sha256").read_text().strip())
    p=json.loads(p_raw.decode("utf-8-sig"))
    original=json.loads(pinned(source/"riscontro.json",p["referenceSha256"]))
    profiles=json.loads(pinned(transfer/"protocollo.json",p["priorProfileProtocolSha256"]).decode("utf-8-sig"))
    comparison=json.loads(pinned(transfer/"riscontro.json",p["priorMeasurementSha256"]))
    for name in ("profiles","sensitivity","apertureRadius","injectionPeakADU"):
        p[name]=profiles[name]
    from hashlib import file_digest
    from zipfile import ZipFile
    from shutil import copyfileobj
    assert capsule.is_file()
    if not verify:
        with capsule.open("rb") as handle:
            assert file_digest(handle,"sha256").hexdigest()==p["historicalInputCapsuleSha256"]
    used=base/"ingressi"
    required=("capture/HeartNebula.zip","capture/riscontro.json","stellar/riscontro.json",
              "runtime/rawpy-0.25.1-cp312-cp312-win_amd64.whl")
    if not verify:
        used.mkdir()
        with ZipFile(capsule) as z:
            for loc in required:
                path=used/loc
                path.parent.mkdir(exist_ok=True)
                with z.open(loc) as source_file,path.open("xb") as target:
                    copyfileobj(source_file,target)
        wheel=used/required[-1]
        assert digest(wheel.read_bytes())=="fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562"
        with ZipFile(wheel) as z:
            for name in z.namelist():
                if name.startswith("rawpy/") and not name.endswith("/"):
                    path=used/"wheel"/name
                    assert ".." not in Path(name).parts
                    path.parent.mkdir(parents=True,exist_ok=True)
                    with path.open("xb") as file:
                        file.write(z.read(name))
    wheel=used/required[-1]
    assert digest(wheel.read_bytes())=="fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562"
    with ZipFile(wheel) as z:
        for name in z.namelist():
            if name.startswith("rawpy/") and not name.endswith("/"):
                assert (used/"wheel"/name).read_bytes()==z.read(name)
    helper=run_path(r"O:\BKL046-ACS17979-visite-riuscite-v1\verifica-carica-17979.py")
    np=helper["np"]
    deps=Path(np.__file__).parent.parent
    module=source/"riferimenti.py"
    boot,marker,_=pinned(module,original["programSha256"]).decode().partition("\ncomparisons = []\n")
    assert marker
    namespace={"__file__":str(module)}
    argv=sys.argv
    try:
        sys.argv=[str(module),str(source),str(used/"capture"),str(used/"stellar/riscontro.json"),str(used/"wheel"),str(deps),str(vc),str(base)]
        exec(compile(boot,str(module),"exec"),namespace)
    finally:
        sys.argv=argv
    images,common,groups,design,basis,x,y,train,scores,cell=(
        namespace[key] for key in ("images","common","groups","design","basis","x","y","train","scores","cell"))
    assert len(groups)==192 and len(original["cases"])==72
    support=[common[s] for s in groups]
    folds={"parity0":train,"parity1":~train}
    cells=np.array([(s[1].start//cell,s[0].start//cell) for s in groups])
    for name,axis,lower in (("left",0,0),("right",0,14),("top",1,0),("bottom",1,10)):
        selected=(cells[:,axis]>=lower)&(cells[:,axis]<lower+2)
        assert int(selected.sum())==(24 if axis==0 else 32)
        folds[name]=~selected

    def medians(bins):
        return np.array([np.median(v) for v in bins])

    def diagnostics(data):
        output={}
        for name,train_mask in folds.items():
            offset,plane=(scores(design,data,train_mask,count) for count in (1,3))
            passed=(plane["medianAbsoluteADU"]<=0.9*offset["medianAbsoluteADU"]
                    and plane["p90AbsoluteADU"]<=offset["p90AbsoluteADU"])
            output[name]=dict(pass_=passed,offset=offset,plane=plane)
        return output

    def fit(data,terms):
        coefficients,_,rank,_=np.linalg.lstsq(design[:,:terms],data,rcond=None)
        assert rank==terms
        return coefficients

    templates={}
    for profile in p["profiles"]:
        dx,dy=x-profile["x"],y-profile["y"]
        angle=radians(profile["degrees"])
        u=cos(angle)*dx+sin(angle)*dy
        v=-sin(angle)*dx+cos(angle)*dy
        sn=p["injectionPeakADU"]*np.exp(-0.5*((u/profile["sigmaX"])**2+(v/profile["sigmaY"])**2))
        region=(dx*dx+dy*dy)<=p["apertureRadius"]**2
        aperture=region[common]
        assert aperture.any()
        templates[profile["name"]]=dict(profile=profile,samples=sn[common],aperture=aperture,
            bins=[sn[s][ok] for s,ok in zip(groups,support,strict=True)], aperturePixels=int(aperture.sum()),
            apertureCenteredOnInjection=True)

    result=[]
    for pair in original["cases"]:
        ref,target=pair["referenceIndex"],pair["targetIndex"]
        delta=images[target]-images[ref]
        bins=[delta[s][ok] for s,ok in zip(groups,support,strict=True)]
        baseline=medians(bins)
        original_cv=diagnostics(baseline)
        for idx,fold in enumerate(pair["folds"]):
            actual=original_cv[f"parity{idx}"]
            assert actual["pass_"]==fold["pass"]
            for model in ("offset","plane"):
                for metric,value in fold[model].items():
                    assert abs(actual[model][metric]-value)<1e-10
        original_fit={count:fit(baseline,count) for count in (1,3)}
        for name,temp in templates.items():
            trial=medians(d+s for d,s in zip(bins,temp["bins"],strict=True))
            signal,ap=temp["samples"],temp["aperture"]
            models={}
            for model,count in (("offset",1),("plane",3)):
                adjustment=basis[common,:count]@(original_fit[count]-fit(trial,count))
                fl=float(adjustment[ap].sum()/signal[ap].sum())
                l2=float(np.sqrt(np.sum(adjustment**2)/np.sum(signal**2)))
                passed=max(abs(fl),l2)<=p["sensitivity"]
                models[model]=dict(relativeFluxError=fl,relativeL2=l2,passed=passed)
            new_cv=diagnostics(trial)
            result.append(dict(reference=ref,target=target,profile=name,models=models,
                originalCv={k:r["pass_"] for k,r in original_cv.items()}, injectedCv={k:r["pass_"] for k,r in new_cv.items()}))
    summary={}
    for name,temp in templates.items():
        rows=[r for r in result if r["profile"]==name]
        assert len(rows)==72
        summary[name]=dict(pairs=72,aperturePixels=temp["aperturePixels"],
            checkerPassAfter=sum(r["injectedCv"]["parity0"] and r["injectedCv"]["parity1"] for r in rows),
            allEdgesPassAfter=sum(all(r["injectedCv"][k] for k in ("left","right","top","bottom")) for r in rows),
            anyEdgePassButPlaneFails=sum(any(r["injectedCv"][k] for k in ("left","right","top","bottom")) and not r["models"]["plane"]["passed"] for r in rows),
            models={model:dict(passed=sum(r["models"][model]["passed"] for r in rows),
                medianFluxError=float(np.median([r["models"][model]["relativeFluxError"] for r in rows])),
                medianRelativeL2=float(np.median([r["models"][model]["relativeL2"] for r in rows]))) for model in ("offset","plane")})
    joint_after=[row for row in result if all(row["injectedCv"].values())]
    joint_before=sum(all(row.values()) for row in {(r["reference"],r["target"]):r["originalCv"] for r in result}.values())
    assert len(result)==504
    field_compare=dict(m8JointPassWithSignalFailure=sum(all(r["injectedCv"].values()) and not r["models"]["plane"]["passed"] for r in comparison["trials"]),
        icJointPassWithSignalFailure=sum(not r["models"]["plane"]["passed"] for r in joint_after))
    report=dict(protocolSha256=digest(p_raw),verifiedHistoricalCheckerboardFolds=144,
                jointBefore=joint_before,fieldComparison=field_compare,summary=summary,trials=result,
                scientificClosures=0,nativeExecutions=0)
    raw=(json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    output=base/"riscontro.json"
    if verify:
        assert output.read_bytes()==raw
    else:
        with output.open("xb") as handle:
            handle.write(raw)
    print(json.dumps(summary))

if __name__=="__main__":
    main()
