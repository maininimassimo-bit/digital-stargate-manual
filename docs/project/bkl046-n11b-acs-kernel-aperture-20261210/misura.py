"""Verify the frozen N11B held-out kernels and measure aperture photometry."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from scipy.signal import convolve2d


ROOT = Path(__file__).resolve().parent
PROTOCOL_SHA = "effa3c09e874a81e6b2b34254a42ecbb684fb383de24de52e1059d635f55f221"
FROZEN_SHA = "acd4fe9d8b4d1d7c6cd2dc477ad39f20cbd8090c71c47f202002021be67ee2a2"
RADII = (2,3,4,5)
Y,X = np.mgrid[-11:12,-11:12]
SQUARED = X*X+Y*Y
CORE = SQUARED<=9
REFERENCE = SQUARED<=25
PLANE = np.stack([np.ones_like(X),X,Y],axis=-1)
KY,KX = np.mgrid[-2:3,-2:3]
RINGS = KX*KX+KY*KY
CLASSES = (0,1,2,4)
BASIS = np.asarray([(RINGS==radius).astype(float)/np.sum(RINGS==radius) for radius in CLASSES])


def checked(path, expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Fixed input differs: {path.name}")
    return raw


def prepare(image,valid):
    if (image.shape!=SQUARED.shape or valid.shape!=image.shape or not valid[REFERENCE].all()
            or not np.isfinite(image[valid]).all()):
        raise ValueError("Invalid matched stellar sample")
    outer=(SQUARED>=36)&(SQUARED<=100)&valid
    design=PLANE[outer]
    rough=np.linalg.lstsq(design,image[outer],rcond=None)[0]
    errors=image[outer]-design@rough
    center=np.median(errors)
    mad=1.4826*np.median(np.abs(errors-center))
    keep=np.abs(errors-center)<=3*mad if mad>0 else np.ones(len(errors),dtype=bool)
    if keep.sum()<30:
        raise ValueError("Insufficient map support for the background fit")
    solution=np.linalg.lstsq(design[keep],image[outer][keep],rcond=None)[0]
    signal=np.where(valid,image-PLANE@solution,0)
    norm=signal[REFERENCE].sum()
    if norm<=0:
        raise ValueError("Nonpositive flux in reference aperture")
    return signal/norm


def residual(left,right):
    return float(np.linalg.norm((left-right)[CORE])/np.linalg.norm(right[CORE]))


def analyze(data, row):
    prefix=f"{row['filter']}_{row['alignment']}"
    valid,target_valid=(data[f"{prefix}_{visit}_valid"] for visit in ("02","01"))
    source,target=(prepare(data[f"{prefix}_{visit}"],data[f"{prefix}_{visit}_valid"])
                   for visit in ("02","01"))
    weights=np.asarray(row["kernelWeightByRing"])
    if weights.shape!=(4,) or not np.isfinite(weights).all() or np.min(weights)<-1e-8 or abs(weights.sum()-1)>1e-8:
        raise ValueError("Frozen weights invalid")
    kernel=np.sum(weights[:,None,None]*BASIS,axis=0)
    candidate=convolve2d(source,kernel,mode="same",boundary="fill")
    base= residual(source,target)
    final=residual(candidate,target)
    if (abs(base-row["identityRelativeResidual"])>1e-12 or
            abs(final-row["heldOutRelativeResidual"])>1e-12):
        raise ValueError("Frozen L2 baseline not reproduced")
    invalid_support=convolve2d((~valid).astype(np.int32),(kernel!=0).astype(np.int32),
                               mode="same",boundary="fill",fillvalue=1)
    apertures={}
    for radius in RADII:
        aperture=SQUARED<=radius*radius
        if np.any(invalid_support[aperture]) or not target_valid[aperture].all():
            apertures[str(radius)]={"status":"invalid-kernel-support"}
            continue
        expected, before, after=(float(profile[aperture].sum()) for profile in (target,source,candidate))
        if expected<=0:
            apertures[str(radius)]={"status":"nonpositive-reference"}
            continue
        initial_error=before/expected-1
        corrected_error=after/expected-1
        apertures[str(radius)]={"status":"measured","referenceFraction":expected,
            "identityRelativeFluxError":initial_error,"kernelRelativeFluxError":corrected_error,
            "kernelImprovedAbsoluteFluxError":abs(corrected_error)<abs(initial_error)-1e-12}
    return {key:row[key] for key in ("filter","alignment","heldOutSourceId","splitTrainingSourceIds")} | {
        "identityL2RelativeResidual":base,"kernelL2RelativeResidual":final,
        "originalL2FivePercentImprovement":row["improvedAtLeastFivePercent"],"apertures":apertures}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    checked(ROOT/"PROTOCOLLO.md",PROTOCOL_SHA)
    frozen=json.loads(checked(args.archive/"riscontro.json",FROZEN_SHA))
    arrays={}
    for name,pin in frozen["arrayPins"].items():
        label=Path(name).stem.removeprefix("immagini-")
        with np.load(BytesIO(checked(args.archive/name,pin)),allow_pickle=False) as archive:
            arrays[label]={key:archive[key] for key in archive.files}
    rows=[analyze(arrays[row["heldOutSourceId"]],row) for row in frozen["rows"]]
    if len(rows)!=12 or len(arrays)!=3:
        raise ValueError("Unexpected frozen holdout set")
    result={"schema":"BKL046_N11B_ACS_KERNEL_APERTURE_V1","protocolSha256":PROTOCOL_SHA,
            "frozenKernelReportSha256":FROZEN_SHA,"sourcePins":frozen["arrayPins"],"rows":rows,
            "independentNewStars":0,"scienceFluxQualified":False,"scientificClosure":False,"nativeExecutions":0}
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        out.write(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n")


if __name__=="__main__":
    main()
