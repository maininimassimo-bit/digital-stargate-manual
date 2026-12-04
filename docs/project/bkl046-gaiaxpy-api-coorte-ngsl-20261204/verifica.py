"""Compare the GaiaXPy release effect over the exact nine-source DR3 NGSL cohort."""
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from subprocess import run
from zipfile import ZipFile
import inspect
import json
import os
import sys

wheels={
 "2.1.2":("GaiaXPy-2.1.2-py3-none-any.whl","db444d8e824834e2a52d8b06937298cc219c3477e471c1441df96bc8bd22fc78"),
 "2.1.5":("gaiaxpy-2.1.5-py3-none-any.whl","b8de474a3132d361c2bcf38cf7de495fd82bb2e2466b2422ebbc758a79f97e2a"),
 "2.2.0":("gaiaxpy-2.2.0-py3-none-any.whl","6a4b9fc7517bb2cadf1e875ed46aad7555a5e31e94052def9b76256bdfb0d2e5"),
}
ingress_pin="77886a9db548ee8c532c32037ed1ff26477623cec98459c767b585c96822ed8e"
plan_pin="9e67534ff809ce72bc7b48d4358ccf5d7c4d7190b0a7a786bd9f52ff5465c9fd"
lock_pin="831b193244aede60337402579116be351f55a647a9c7c0065a079ea831fa0f56"


def pinned(path,want):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=want:
        raise ValueError(f"Different pinned bytes: {path.name}")
    return raw


def cohort(root):
    data=json.loads(pinned(root/"riscontro-coefficienti.json",ingress_pin))["targets"]
    ids={int(r["sourceId"]) for r in data}
    if len(data)!=9 or len(ids)!=9:
        raise ValueError("Unexpected nine-source census")
    for row in data:
        if row["csv"]!=row["sourceId"]+"-continuous-row.csv":
            raise ValueError("Source path not bound to identity")
        pinned(root/row["csv"],row["csvSha256"])
    return data


def write_json(path,value):
    with path.open("x",encoding="utf-8",newline="\n") as out:
        print(json.dumps(value,indent=2,sort_keys=True,allow_nan=False),file=out)


def measure(tag,out,archive,packages,deps):
    sys.path[:0]=[str(packages),str(deps)]
    attempts=[]
    def offline(event,_):
        if event in ("socket.connect","socket.getaddrinfo","socket.gethostbyname"):
            attempts.append(event)
            raise OSError("Network disabled")
    sys.addaudithook(offline)

    import gaiaxpy
    import numpy as np
    if version("gaiaxpy")!=tag or not Path(gaiaxpy.__file__).resolve().is_relative_to(packages.resolve()):
        raise ValueError("Wrong imported release")
    imported=len(attempts)
    runtime={k:version(k) for k in ("numpy","astropy","scipy","pandas","hdfs","astroquery")}
    calibrated=[]
    metrics=[]
    opt={"release":"dr3","disable_info":True} if "release" in inspect.signature(gaiaxpy.calibrate).parameters else {}
    for item in cohort(archive):
        frames,wave=gaiaxpy.calibrate(archive/item["csv"],with_correlation=True,save_file=False,**opt)
        if len(frames)!=1 or len(wave)!=343 or str(int(frames.iloc[0]["source_id"]))!=item["sourceId"]:
            raise ValueError(f"Wrong source or shape: {item['sourceId']}")
        row=frames.iloc[0]
        flux,error,correlation=(np.asarray(row[key],dtype=float) for key in ("flux","flux_error","correlation"))
        if correlation.shape!=(58653,) or not np.isfinite(np.r_[flux,error,correlation]).all() or np.any(error<=0):
            raise ValueError("Nonfinite or nonpositive output")
        calibrated.append((wave,flux,error,correlation))
        metrics.append(dict(sourceId=item["sourceId"],csvSha256=item["csvSha256"]))
    if len(attempts)!=imported:
        raise ValueError("Calibration attempted network access")
    names=("wave","flux","error","correlation")
    np.savez(out/"arrays.npz",**{key:np.stack([item[i] for item in calibrated]) for i,key in enumerate(names)})
    write_json(out/"runtime.json",dict(version=tag,dependencies=runtime,sources=metrics,
                                      blockedNetworkAttemptsAtImport=imported,blockedNetworkAttemptsAtCalibration=0))


def weights(np,wave,low,high):
    grid=np.r_[low,wave[(wave>low)&(wave<high)],high]
    idx=np.clip(np.searchsorted(wave,grid,side="right")-1,0,len(wave)-2)
    fraction=(grid-wave[idx])/(wave[idx+1]-wave[idx])
    step=np.diff(grid)
    trap=np.r_[step[0],step[:-1]+step[1:],step[-1]]/2
    total=np.bincount(idx,trap*(1-fraction),minlength=len(wave))
    total+=np.bincount(idx+1,trap*fraction,minlength=len(wave))
    np.testing.assert_allclose(total.sum(),high-low,rtol=1e-14)
    return total


def main():
    out,archive,wheel_root,package_root,deps,lock=map(Path,sys.argv[1:])
    pinned(lock,lock_pin)
    plan=json.loads(pinned(archive/"protocollo-confronto-ngsl.json",plan_pin))
    observed=cohort(archive)
    all_runtime=[]
    arrays={}
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1")
    for tag,(name,h) in wheels.items():
        wheel=wheel_root/name
        pinned(wheel,h)
        package=package_root/tag
        with ZipFile(wheel) as payload:
            for item in payload.infolist():
                if item.is_dir():
                    continue
                extracted=package/item.filename
                if extracted.read_bytes()!=payload.read(item):
                    raise ValueError(f"Different extracted wheel file: {tag}")
        dest=out/tag
        dest.mkdir()
        completed=run([sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),
                       "child",tag,str(dest),str(archive),str(package),str(deps)],
                      text=True,encoding="utf-8",errors="replace",env=env,capture_output=True,timeout=140)
        for label,text in (("stdout",completed.stdout),("stderr",completed.stderr)):
            with (dest/(label+".txt")).open("x",encoding="utf-8",newline="\n") as f:
                f.write(text)
        if completed.returncode:
            raise RuntimeError(f"{tag}: {completed.stderr.splitlines()[-1]}")
        all_runtime.append(json.loads((dest/"runtime.json").read_bytes()))
    if any(row["dependencies"]!=all_runtime[0]["dependencies"] or row["sources"]!=all_runtime[0]["sources"]
           for row in all_runtime):
        raise ValueError("Dependency or source mismatch")

    sys.path.insert(0,str(deps))
    import numpy as np
    for tag in wheels:
        with np.load(out/tag/"arrays.npz",allow_pickle=False) as pack:
            arrays[tag]={key:pack[key] for key in ("wave","flux","error","correlation")}
    older,repeat,new=(arrays[k] for k in wheels)
    same_older=all(np.array_equal(older[key],repeat[key]) for key in older)
    same_primary=all(np.array_equal(older[key],new[key]) for key in ("flux","error","wave"))
    if not (same_older and same_primary):
        raise ValueError("Unexpected spectra changes across the pinned cohort")
    rows=[]
    for n,item in enumerate(observed):
        old_corr,new_corr=(np.eye(343) for _ in range(2))
        i,j=np.tril_indices(343,k=-1)
        old_corr[i,j]=old_corr[j,i]=older["correlation"][n]
        new_corr[i,j]=new_corr[j,i]=new["correlation"][n]
        old_eig,old_vectors=np.linalg.eigh(old_corr)
        new_eig=np.linalg.eigvalsh(new_corr)
        mode=old_vectors[:,0]
        combined=[]
        for lo,hi in plan["binsNm"]:
            w=weights(np,new["wave"][n],lo,hi)*new["error"][n]
            older_var=float(w@old_corr@w)
            new_var=float(w@new_corr@w)
            combined.append(dict(bandNm=[lo,hi],historicalVariance=older_var,currentVariance=new_var,
                historicalOverCurrentStdDev=(older_var/new_var)**.5 if min(older_var,new_var)>0 else None))
        rows.append(dict(sourceId=item["sourceId"],target=item["target"],
            oldMinEigenvalue=float(old_eig[0]),newMinEigenvalue=float(new_eig[0]),
            oldNegativeEigenvalueCount=int((old_eig < -1e-8).sum()),
            newNegativeEigenvalueCount=int((new_eig < -1e-8).sum()),
            oldAndNewVarianceInOldMinimumMode=[float(mode@old_corr@mode),float(mode@new_corr@mode)],
            maxPackedCorrelationDifference=float(np.max(np.abs(older["correlation"][n]-new["correlation"][n]))),
            bandVariance=combined))
    result=dict(schema="BKL046_GAIAXPY_NGSL_COHORT_API_COVARIANCE_V1",
                provenance=dict(ingressSha256=ingress_pin,planSha256=plan_pin,depsLockSha256=lock_pin),
                versions=all_runtime,oldVersionsByteEquivalentArrays=same_older,
                allVersionsExactGridFluxAndMarginalErrors=same_primary,
                rows=rows,nativePixInsightRuns=0,scientificClosures=0)
    write_json(out/"riscontro.json",result)
    print(json.dumps([[r["target"],r["oldNegativeEigenvalueCount"],r["oldMinEigenvalue"],
                       r["newMinEigenvalue"],[b["historicalOverCurrentStdDev"] for b in r["bandVariance"]]]
                       for r in rows]))


if sys.argv[1]=="child":
    measure(sys.argv[2],*map(Path,sys.argv[3:]))
else:
    main()