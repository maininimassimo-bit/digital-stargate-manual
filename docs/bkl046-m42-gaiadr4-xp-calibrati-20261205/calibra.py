"""Calibrate all 44 archived Gaia DR4 BP/RP spectra with covariance, offline."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import zipfile

SOURCE_PIN="515f1c06a173b00c0d9072f5e133384e5c17b6a373652395b3eb82c1af30fd8e"
RUNTIME_PIN="53feb5b3cc9c7507aabb1f2c884c2cd866179201dcbe61651f00681339565f37"


def pinned(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Pin differs for {path.name}")
    return raw


def main():
    source,scales,root,dependencies,output=map(Path,sys.argv[1:])
    document=json.loads(pinned(source,SOURCE_PIN))
    overlay=root/"runtime"
    for item in json.loads(pinned(root/"runtime.json",RUNTIME_PIN)):
        wheel=root/item["filename"]
        pinned(wheel,item["sha256"])
        with zipfile.ZipFile(wheel) as archive:
            for info in archive.infolist():
                if not info.is_dir() and archive.read(info)!=(overlay/info.filename).read_bytes():
                    raise ValueError(f"Runtime member differs: {info.filename}")
    sys.path[:0]=[str(overlay),str(dependencies)]
    handle=os.add_dll_directory(r"C:\Program Files\PixInsight\bin")

    def offline(event,args):
        if event in {"socket.connect","socket.getaddrinfo","socket.gethostbyname","socket.sendto"}:
            raise RuntimeError("The offline run forbids network requests")

    sys.addaudithook(offline)
    import numpy as np
    import pandas as pd
    import gaiaxpy
    if gaiaxpy.__version__!="3.0.0" or not Path(gaiaxpy.__file__).resolve().is_relative_to(overlay.resolve()):
        raise ValueError("Unexpected GaiaXPy module")
    scalar=json.loads(pinned(scales,"c7a30cb86a40e2c14f4eaa2e99fe9538b70ca55c0b822412409b35c0e2aa4cee"))
    combined=[]
    for coefficients,scale in zip(document["records"],scalar["records"],strict=True):
        if any(coefficients[key]!=scale[key] for key in ("source_id","solution_id")):
            raise ValueError("Coefficient and scale source identifiers differ")
        if any(not np.isfinite(scale[key]) or scale[key]<=0 for key in ("bp_standard_deviation","rp_standard_deviation")):
            raise ValueError("Invalid scale")
        combined.append(coefficients | scale)
    df=pd.DataFrame(combined).astype({"source_id":"int64","solution_id":"int64"})
    spectral_fields=[key for key in df.columns if any(key.endswith(suffix) for suffix in
                     ("_coefficients","_coefficient_errors","_coefficient_correlations"))]
    for key in spectral_fields:
        df[key]=df[key].map(lambda v:np.asarray(v,dtype=np.float64))
    grid=np.arange(336.,1021.,2.)
    sampled,wavelength=gaiaxpy.calibrate(df,sampling=grid,save_file=False,with_correlation=True,
                                        release="dr4",disable_info=True)
    ids=np.asarray(sampled["source_id"],dtype=np.int64)
    flux=np.stack(sampled["flux"])
    error=np.stack(sampled["flux_error"])
    corr=np.stack(sampled["correlation"])
    if ids.tolist()!=df["source_id"].tolist() or not np.array_equal(wavelength,grid):
        raise ValueError("Output scope differs")
    if flux.shape!=error.shape or flux.shape!=(44,len(grid)) or corr.shape!=(44,len(grid)*(len(grid)-1)//2):
        raise ValueError(f"Unexpected calibrated shapes {flux.shape} {error.shape} {corr.shape}")
    if not all(np.isfinite(a).all() for a in (flux,error,corr)) or np.any(error<0) or np.any(np.abs(corr)>1+1e-8):
        raise ValueError("Invalid sampled flux, error or correlation")
    with output.open("xb") as stream:
        np.savez(stream,sourceId=ids,wavelengthNm=wavelength,flux=flux,fluxError=error,correlation=corr)
    print(json.dumps({"sources":len(ids),"wavelengthPoints":len(grid),"correlationPairsPerSource":corr.shape[1],
                      "negativeFluxSamples":int(np.count_nonzero(flux<0)),
                      "sha256":sha256(output.read_bytes()).hexdigest()}))
    handle.close()


if __name__=="__main__":
    main()