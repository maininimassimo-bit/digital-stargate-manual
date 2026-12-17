"""Verify archived native scale sweep and recompute pixel and aperture errors."""
from hashlib import sha256
import json
from math import fsum, sqrt
from pathlib import Path
from statistics import median
import sys
from types import ModuleType

KERNEL_SHA = "5de0846facc4ab313bec9bfe5dbbb3496bf23b4931e4ed8446869349d4f76d78"
ZIP_SHA = "f8cb03a06017b652245b5744859019387a867c55efcf6d891bc79aeb20f2b992"
STUDY_SHA = "2f9eb7563691446cb8674df05a96d3b0215aeaca3742c131daa8e3b83a9922a6"
WIDTH=256
SOURCES=("psf","multiscale")
SCALES=(32,128,1024)


def reused(path):
    raw=Path(path).read_bytes()
    assert sha256(raw).hexdigest()==KERNEL_SHA
    code=ModuleType("ln_affine")
    exec(compile(raw,"ln_affine","exec"),code.__dict__)
    return code


def masks(x,y):
    assert 8<=x<WIDTH-8 and 8<=y<WIDTH-8
    aperture,sky=[],[]
    for dy in range(-8,9):
        for dx in range(-8,9):
            radius=max(abs(dx),abs(dy))
            index=(y+dy)*WIDTH+x+dx
            if radius<=4:
                aperture.append(index)
            elif radius>=6:
                sky.append(index)
    assert len(aperture)==81 and len(sky)==168
    return aperture,sky


def flux(values,aperture,sky):
    return fsum(values[i] for i in aperture)-len(aperture)*fsum(values[i] for i in sky)/len(sky)


def cases(root,kernel):
    folder="local-normalization-scale-analysis-v1"
    files=kernel.read_archive(root,folder,"scala",ZIP_SHA,37)
    raw_study=(root/folder/"Studio-LocalNormalization-scala-v1.json").read_bytes()
    assert sha256(raw_study).hexdigest()==STUDY_SHA
    historic={r["caseID"]:r["channels"][0] for r in json.loads(raw_study)["checks"]}
    protocol=json.loads(files["evidence/033-Protocollo-LocalNormalization-scala-v1.json"])
    assert protocol["status"]=="FROZEN_WITHIN_METHOD_SCALE_RESPONSE_BEFORE_EXECUTION"
    plan={r["id"]:r for r in protocol["cases"]}
    inp=json.loads(files["evidence/032-input.json"])
    parent=json.loads(files["evidence/034-input.json"])
    report=json.loads(files["evidence/026-receipt.json"])
    assert report["status"]=="COMPLETED_NATIVE_LN_SCALE_CHANNEL_CONTRACT" and report["build"]==1706
    assert report["planSha256"]==inp["planSha256"]
    assert report["newIndependentNoiseFields"]==0 and len(report["cases"])==6
    reference_bytes,reference=kernel.pixels(kernel.leaf(files,"reference.xisf"))
    assert reference_bytes==kernel.PIXELS.pack(*inp["reference"][0])
    assert reference_bytes==kernel.PIXELS.pack(*parent["referencePixels"])
    target,=inp["target"]
    target_bytes=kernel.PIXELS.pack(*target)
    m=[masks(x,y) for x,y,_ in parent["stars"]]
    norm=[flux(reference,*mask) for mask in m]
    assert len(m)==64 and min(norm)>0

    outputs={}
    for observed in report["cases"]:
        ident=observed["caseID"]
        assert ident in plan and ident not in outputs
        settings=plan[ident]
        for field in ("method","noScale","scale"):
            assert observed[field]==settings[field]
        assert settings["localScale"]==observed["localScaleCorrections"]
        assert observed["status"]=="OBSERVED" and observed["saved"] and observed["geometry"]==kernel.GEOMETRY
        assert observed["referenceDifference"]==observed["reopenDifference"]==0
        packed,pixels=kernel.pixels(kernel.leaf(files,ident+".xisf"))
        samples,=observed["outputPixels"]
        assert packed==kernel.PIXELS.pack(*samples)
        rejected = observed["scale"]==1024
        assert observed["executeReturned"] is not rejected
        if rejected:
            assert packed==target_bytes
            log=kernel.leaf(files,ident+"-console.log").decode("utf-8-sig")
            assert "Insufficient image dimensions for the selected normalization scale" in log
        diff=kernel.difference(pixels,reference)
        ratios=[flux(pixels,*mask)/base for mask,base in zip(m,norm,strict=True)]
        ap={"medianRatio":median(ratios),"relativeRmse":sqrt(fsum((q-1)**2 for q in ratios)/len(ratios)),
            "minRatio":min(ratios),"maxRatio":max(ratios)}
        published=historic[ident]
        for value,key in ((diff["rmse"],"referenceRMSE"),(diff["maxAbs"],"maximumReferenceError"),
                          (ap["medianRatio"],"pairedApertureMedianRatio"),(ap["relativeRmse"],"pairedApertureRelativeRMSE")):
            assert abs(value-published[key])<1e-12
        outputs[ident]={"method":observed["method"],"scale":observed["scale"],"localScaleCorrections":settings["localScale"],
                        "returned":observed["executeReturned"],"toReference":diff,"aperture":ap,
                        "dimensionRejection":rejected,"inputPreservedBitExact":packed==target_bytes}
    comparison={}
    for method in SOURCES:
        lo,hi=(outputs[f"{method}_scale_{scale}"] for scale in SCALES[:2])
        comparison[method]={"pixelRmseRatio128To32":hi["toReference"]["rmse"]/lo["toReference"]["rmse"],
            "apertureRmseRatio128To32":hi["aperture"]["relativeRmse"]/lo["aperture"]["relativeRmse"]}
    return {"schema":"BKL046-LN-scale-native-replay-v651","build":1706,"archiveSha256":ZIP_SHA,
            "historicalStudySha256":STUDY_SHA,"verifiedMembers":len(files),"xisfBitExact":7,
            "pairedApertures":len(m),"cases":outputs,"withinMethodRatios":comparison,
            "newIndependentNoiseFields":0,"newNativeRuns":0,"scientificClosure":False}


if __name__=="__main__":
    root,prior,out=map(Path,sys.argv[1:])
    report=cases(root,reused(prior))
    with out.open("x",encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(report,indent=2)+"\n")
