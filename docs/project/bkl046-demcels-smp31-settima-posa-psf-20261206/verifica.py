"""Evaluate the frozen SMP31 reciprocal-PSF comparison on a seventh short exposure."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy import units as u
import numpy as np


ROOT=Path(__file__).parent.parent
NATIVE=ROOT/"BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
RECOVERED=ROOT/"BKL046-DeMCELS-SMP31-file-esclusi-20261206"
EMPIRIC=ROOT/"BKL046-DeMCELS-SMP31-PSF-empirica-20261206"
PINS={
    "nativeCode":"619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c",
    "recoveredReport":"8a23314c35e2e460c89a756b299e559209825d92a2536d677148546a5c785d21",
    "empiricalCode":"a779c92753f5c9d5a1e433e5ed18cb8e5024b6ce7a282683566c06447fb986d1",
    "empiricalReport":"2f956bb4143170d1b51c4cb184167852003c782cbbeefdf509f5aef68c2f184f",
}
OBS="c4d_190109_045932"


def read(path,key):
    val=path.read_bytes()
    if sha256(val).hexdigest()!=PINS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return val


def scoped(path,key):
    ctx={"__name__":"pinned_code","__file__":str(path)}
    exec(compile(read(path,key),str(path),"exec"),ctx)
    return ctx


def processed_row(row):
    return dict(scienceDetector=row["scienceSubset"],fullMask=row["fullMask"],
                detectorsContainingSource=[dict(actualFitsHduIndex=row["actualHduIndex"])])


def measure(frame,sources,training,held,emp,psf):
    image,dq,wcs,_=frame
    masked=np.where(dq==0,image,np.nan)
    library,rejected={},{}
    for sid,pos in sorted(sources.items()):
        try:
            fit=psf["width"](masked,wcs,pos,0)
            center=wcs.pixel_to_world(*fit["centroidXY"])
            library[sid]=emp["sample"](frame,center)
        except ValueError as exc:
            rejected[sid]=str(exc)
    kernel,audit=emp["kernels"]([library[s] for s in sorted(training & library.keys())])
    return kernel,{s:library[s] for s in sorted(held & library.keys())},audit|{"excluded":rejected}


def summarize(rows,metric):
    dif=[r["empirical"][metric]-r["gaussian"][metric] for r in rows]
    return dict(evaluated=len(dif),empiricalImproves=sum(v<0 for v in dif),
                medianDelta=float(np.median(dif)))


def run():
    core=scoped(NATIVE/"verifica.py","nativeCode")
    emp=scoped(EMPIRIC/"verifica.py","empiricalCode")
    prior=json.loads(read(EMPIRIC/"riscontro.json","empiricalReport"))
    extra=json.loads(read(RECOVERED/"riscontro.json","recoveredReport"))
    accepted={r["version"]:r for r in extra["observations"] if r["observation"]==OBS}
    assert sorted(accepted)==["req","vx"] and all(r["exposureSeconds"]==30 for r in accepted.values())
    assert all(r["measurements"]["maskAtNearestPixel"]==0 for r in accepted.values())
    assert OBS not in {r["short"] for r in prior["cases"]}
    photo,psf,align,cal_code,mask=(core["program"](x) for x in
        ("photometry","psf","align","calibrationCode","mask"))
    stars=dict(cal_code["candidates"](core["read"]("catalog")[1]))
    cal=json.loads(core["read"]("calibration")[1])
    train,held=set(cal["trainingSourceIds"]),set(cal["holdoutSourceIds"])
    assert set(stars)==train|held and not train&held
    base,=[r for r in json.loads(core["read"]("detectors")[1])["observations"] if r["observation"]==core["C"]]
    dst=photo["prepare"](core["DETECTORS"],base)
    dst_models,dst_held,dst_audit=measure(dst,stars,train,held,emp,psf)
    dst_stellar=align["stars_measure"](dst,list(stars.items()),photo,psf)
    point=mask["SOURCE"]
    dst_sample=emp["sample"](dst,point)
    outcomes={}
    for version,row in sorted(accepted.items()):
        src=photo["prepare"](RECOVERED,processed_row(row))
        models,src_held,model_audit=measure(src,stars,train,held,emp,psf)
        src_stellar=align["stars_measure"](src,list(stars.items()),photo,psf)
        fit=align["estimate"](src_stellar,dst_stellar,train,held)
        east,north=fit["shiftEastNorthArcsec"]
        center=point.spherical_offsets_by(-east*u.arcsec,-north*u.arcsec)
        scaled=fit["photometry"][0]["scale"]
        target=emp["compare_short"](emp["sample"](src,center),dst_sample,models,dst_models,scaled)
        checked,failed={},{}
        for sid in sorted(src_held.keys() & dst_held.keys()):
            try:
                checked[sid]=emp["compare_short"](src_held[sid],dst_held[sid],models,dst_models,scaled)
            except ValueError as exc:
                failed[sid]=str(exc)
        assert len(checked)>=2
        outcomes[version]=dict(separateProcessingResultForSameExposure=True,kernelAudit=model_audit,
                               centroidShiftEastNorthArcsec=[east,north],
                               stellarScale=scaled,stellarScaleFit=fit["photometry"][0],
                               heldStars=checked,heldFailures=failed,nebula=target,
                               heldShapeSummary=summarize(list(checked.values()),"shapeOnlyRmsOverReference"),
                               heldFixedScaleSummary=summarize(list(checked.values()),"scaledRmsOverReference"))

    return dict(schema="BKL046_SMP31_SEVENTH_SHORT_PSF_VALIDATION_V1",inputs=PINS,observation=OBS,
                independentShortObservationsAdded=1,versionsAreIndependentExposures=False,
                priorSixShortResultsRemainedUnmodified=True,sameLongReference=core["C"],
                dstKernelAudit=dst_audit,scientificClosure=False,outcomes=outcomes)


if __name__=="__main__":
    result=run()
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")

