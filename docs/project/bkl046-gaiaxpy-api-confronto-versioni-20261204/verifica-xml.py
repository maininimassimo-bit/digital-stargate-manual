"""Compare three pinned GaiaXPy releases via their public API on one local DR3 source."""
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path, PurePosixPath
from subprocess import run
from zipfile import ZipFile
import inspect
import json
import os
import sys
import warnings

versions={
    "2.1.2":("GaiaXPy-2.1.2-py3-none-any.whl","db444d8e824834e2a52d8b06937298cc219c3477e471c1441df96bc8bd22fc78"),
    "2.1.5":("gaiaxpy-2.1.5-py3-none-any.whl","b8de474a3132d361c2bcf38cf7de495fd82bb2e2466b2422ebbc758a79f97e2a"),
    "2.2.0":("gaiaxpy-2.2.0-py3-none-any.whl","6a4b9fc7517bb2cadf1e875ed46aad7555a5e31e94052def9b76256bdfb0d2e5"),
}
input_pin="a8851494610614b3fbb5606b2f6795186331466834a2cdc1f0b12fb51b961a03"
reference_pin="8c169c67b5220423de33c46475568d6942e3cc2d9a0e56669bf9fd7ecd11637f"
dependency_pin="831b193244aede60337402579116be351f55a647a9c7c0065a079ea831fa0f56"
case="Source-ESA-XP_CONTINUOUS-4458990005388621952-v1.zip"


def check(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Different pinned bytes: {path.name}")
    return raw


def stage(wheel,digest,target):
    check(wheel,digest)
    if target.exists() and not target.is_dir():
        raise ValueError("Dependency target collided with a file")
    target.mkdir(exist_ok=True)
    with ZipFile(wheel) as archive:
        for member in archive.infolist():
            parts=PurePosixPath(member.filename)
            if parts.is_absolute() or any(p in (".","..") or "\\" in p or ":" in p for p in parts.parts):
                raise ValueError("Unsafe wheel member")
            dest=target.joinpath(*parts.parts)
            if not dest.resolve().is_relative_to(target.resolve()):
                raise ValueError("Wheel member leaves version directory")
            if member.is_dir():
                dest.mkdir(parents=True,exist_ok=True)
                continue
            content=archive.read(member)
            dest.parent.mkdir(parents=True,exist_ok=True)
            if dest.exists():
                if dest.read_bytes()!=content:
                    raise ValueError("Existing dependency file differs")
            else:
                with dest.open("xb") as file:
                    file.write(content)


def child(candidate,directory,packages,deps,archive):
    source=directory/"XP_CONTINUOUS_Gaia_DR3_4458990005388621952.xml"
    check(archive/case,input_pin)
    with ZipFile(archive/case) as z:
        if z.namelist()!=[source.name]:
            raise ValueError("Unexpected source archive members")
        raw=z.read(source.name)
    if sha256(raw).hexdigest()!="5ce3f1bba76a21f8ea598118506254165c24688551974e7c969e8eaf0c36435a":
        raise ValueError("Unexpected XML bytes")
    with source.open("xb") as file:
        file.write(raw)
    check(archive/"reference.npz",reference_pin)
    check(archive/"requirements-273.lock",dependency_pin)
    sys.path[:0]=[str(packages),str(deps)]

    blocked=[]
    def offline(event,data):
        if event in ("socket.connect","socket.getaddrinfo","socket.gethostbyname"):
            blocked.append(event)
            raise OSError("Network disabled for this sample")
    sys.addaudithook(offline)

    import gaiaxpy
    import numpy as np
    from astropy.io import fits
    package_location=Path(gaiaxpy.__file__).resolve()
    if not package_location.is_relative_to(packages.resolve()) or version("gaiaxpy")!=candidate:
        raise ValueError("Wrong imported version")
    common={k:version(k) for k in ("numpy","scipy","astropy","pandas","hdfs","astroquery")}
    if common["hdfs"]!="2.7.3":
        raise ValueError("Wrong HDFS dependency version")
    import_blocks=len(blocked)
    options=inspect.signature(gaiaxpy.calibrate).parameters
    extras={"release":"dr3","disable_info":True} if "release" in options else {}
    output=directory/"api.fits"
    if output.exists():
        raise ValueError("API output already exists")
    frame,wave=gaiaxpy.calibrate(source,with_correlation=True,save_file=True,
        output_path=directory,output_file="api",output_format="fits",**extras)
    plain,plain_wave=gaiaxpy.calibrate(source,with_correlation=False,save_file=False,**extras)
    if len(blocked)!=import_blocks:
        raise ValueError("Calibration attempted network access")
    if len(frame)!=1 or len(plain)!=1 or str(frame.iloc[0]["source_id"])!="4458990005388621952":
        raise ValueError("Unexpected source identity")
    row=frame.iloc[0]
    flux,error,packed=(np.asarray(row[key],dtype=float) for key in ("flux","flux_error","correlation"))
    wave=np.asarray(wave,dtype=float)
    if not (np.all(np.isfinite(flux)) and np.all(np.isfinite(error)) and
            np.all(error>0) and np.all(np.isfinite(packed))):
        raise ValueError("Unexpected nonfinite public output")
    i,j=np.tril_indices(len(wave),k=-1)
    if len(packed)!=len(i):
        raise ValueError("Unexpected packing size")
    matrix=np.eye(len(wave))
    matrix[i,j]=matrix[j,i]=packed
    covariance=matrix*np.outer(error,error)
    eigen=np.linalg.eigvalsh(matrix)
    with fits.open(output,memmap=False) as hdus:
        f=hdus[1].data
        fits_agrees=bool(str(f["source_id"][0])==str(row["source_id"]) and
           all(np.array_equal(f[k][0],np.asarray(v,dtype=f[k].dtype.base))
               for k,v in (("flux",flux),("flux_error",error),("correlation",packed))))
    unchanged=all(np.array_equal(a,b) for a,b in (
        (plain_wave,wave),(plain.iloc[0]["flux"],flux),(plain.iloc[0]["flux_error"],error)))

    def diff(a,b):
        return float(np.linalg.norm(a-b)/np.linalg.norm(b))

    with np.load(archive/"reference.npz",allow_pickle=False) as reference:
        grid_matches=bool(np.array_equal(wave,reference["gridNm"]))
        if grid_matches:
            ratios={
                "conditionalFluxRelativeL2":diff(flux,reference["predictedFlux"]),
                "conditionalErrorRelativeL2":diff(error,reference["predictedError"]),
                "conditionalCovarianceRelativeFrobenius":diff(covariance,reference["conditionalCovariance"]),
                "esaFluxRelativeL2":diff(flux,reference["ESAFlux"]),
            }
            response=((wave>=500)&(wave<=600)).astype(float)
            test_variance=float(response@covariance@response)
            ref_variance=float(response@reference["conditionalCovariance"]@response)
            ratios["diagnostic500To600NmVarianceRatio"]=test_variance/ref_variance
        else:
            ratios=None
    data=dict(gaiaxpy=candidate,dependencies=common,samples=len(wave),correlations=len(packed),
        noCorrelationFlagPreservesFluxAndErrors=unchanged,fitsReadbackMatchesApi=fits_agrees,
        gridMatchesPinnedReference=grid_matches,minCorrelationEigenvalue=float(eigen[0]),
        maxAbsoluteCorrelation=float(np.max(np.abs(packed))),comparison=ratios,
        sourceId=str(row["source_id"]),releaseOptionAvailable="release" in options,
        blockedNetworkAttemptsAtImport=import_blocks,blockedNetworkAttemptsAtCalibration=0)
    with (directory/"metrics.json").open("x",encoding="utf-8",newline="\n") as f:
        print(json.dumps(data,indent=2,sort_keys=True,allow_nan=False),file=f)
    np.savez(directory/"public-arrays.npz",flux=flux,error=error,correlation=packed,wave=wave)


def main():
    directory,wheels,archive,deps=map(Path,sys.argv[1:])
    runtime=directory.parent/"packages"
    runtime.mkdir(exist_ok=True)
    observations=[]
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1")
    for candidate,(file,digest) in versions.items():
        dependency=runtime/candidate
        stage(wheels/file,digest,dependency)
        result=directory/candidate
        result.mkdir()
        completed=run([sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"child",
             candidate,str(result),str(dependency),str(deps),str(archive)],
             capture_output=True,text=True,encoding="utf-8",errors="replace",env=env,timeout=140)
        for label,message in (("stdout",completed.stdout),("stderr",completed.stderr)):
            with (result/(label+".txt")).open("x",encoding="utf-8",newline="\n") as f:
                f.write(message)
        if completed.returncode:
            observations.append(dict(gaiaxpy=candidate,exitCode=completed.returncode,
                                     exceptionLastLine=completed.stderr.splitlines()[-1]))
        else:
            observations.append(json.loads((result/"metrics.json").read_bytes()))
    successful=[row["dependencies"] for row in observations if "dependencies" in row]
    if not successful or any(row!=successful[0] for row in successful):
        raise ValueError("Successful runs did not use a common dependency version set")
    result=dict(schema="BKL046_GAIAXPY_MULTI_RELEASE_REAL_DR3_XML_API_V2",inputSha256=input_pin,
        referenceSha256=reference_pin,lockSha256=dependency_pin,
        releases=[dict(version=k,wheelSha256=h) for k,(_,h) in versions.items()],
        observations=observations,nativePixInsightRuns=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as f:
        print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)
    print(json.dumps(observations))


if sys.argv[1]=="child":
    child(sys.argv[2],*map(Path,sys.argv[3:]))
else:
    main()