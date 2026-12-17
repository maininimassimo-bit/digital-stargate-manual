import hashlib
import itertools
import json
from pathlib import Path
import sys
from astropy.io import fits
import numpy as np


def pinned(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError(f"{path.name}: inconsistent SHA-256")
    return raw


def main():
    report,original,output=map(Path,sys.argv[1:])
    raw=pinned(report,"4a21026fbb7c648aefc342064f5f04aef1dfd7c3e9781766247264fc30a54883")
    data=json.loads(raw)
    fit=pinned(original/"proietta.py","8b6b96bf724d500167033ab4183e65649dcd2f7c17e0996bec095d4f36d21f7a")
    ctx=dict(__name__="fixed_projection")
    exec(compile(fit,"frozen-convolution","exec"),ctx)
    path=original/"wfc3_uvis2_f487n.fits"
    pinned(path,"4d70386091ff85199ac81a2b75f76d59a9093f4fafcb210cb59b6c2b5b385789")
    with fits.open(path) as f:
        grid=f[1].data["WAVELENGTH"].astype(float)
        curve=f[1].data["THROUGHPUT"].astype(float)
    scenarios=[]
    for visit in data["observations"]:
        air=np.array(visit["wavelengthAirAngstrom"])
        prior={}
        case_key=("fitRadiusArcsec","backgroundDegree","beta")
        for source in visit["cases"]:
            if source["model"]=="target_only":
                for shift,slope in itertools.product((-1,0,1),(-4,0,4)):
                    key=tuple(source[k] for k in case_key)+(shift,slope)
                    prior[key]=ctx["detector"](grid,curve,air,np.array(source["normalizedTargetProfile"]),
                                              shift,slope,[4848,4882])[0]
        for case in visit["cases"]:
            if case["model"]!="target_plus_three_HST_neighbours":
                continue
            for shift,slope in itertools.product((-1,0,1),(-4,0,4)):
                key=tuple(case[k] for k in case_key)+(shift,slope)
                contrast,coverage=ctx["detector"](grid,curve,air,np.array(case["normalizedTargetProfile"]),
                                                  shift,slope,[4848,4882])
                scenarios.append(dict(role=visit["role"],case={k:case[k] for k in case_key},
                    slope=slope, vacuumShiftAngstrom=shift, observedPassbandWeight=coverage,
                    nearestRadialDeltaArcsec=case["nearestRadialDeltaArcsec"],
                    targetOnly=prior[key], withNeighbours=contrast, change=contrast-prior[key]))
    assert len(scenarios)==648
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema="BKL046_MUSE_HBETA_HST_DEBLENDED_PROJECTION_V1",
                       deblendReportSha256=hashlib.sha256(raw).hexdigest(), scenarios=scenarios,
                       spectralRemainderNormalizedToContinuum=True, independentLineFluxMeasured=False),
                  f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
