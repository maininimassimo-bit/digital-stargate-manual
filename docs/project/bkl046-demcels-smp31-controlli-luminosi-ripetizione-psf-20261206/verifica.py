"""Repeat the bright SMP31 controls across six short exposures, before and after PSF matching."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
import numpy as np

ROOT=Path(__file__).parent.parent
RECOVER=ROOT/"BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206/verifica.py"
RECOVER_SHA="619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c"
CAT=ROOT/"BKL046-DeMCELS-SMP31-controlli-luminosi-Gaia-20261206/riscontro.json"
CAT_SHA="9d06f74e6bed617bd356f1e41eed0be01d326349978973fc0fe71a1875166ef4"
BRIGHT=ROOT/"BKL046-DeMCELS-SMP31-controlli-luminosi-S1-20261206/riscontro.json"
BRIGHT_SHA="16061e18bba702828931e70890e96b30c335eb65df066655ad177ca3b66f4089"
RADII=(2.5,3.5)


def checked(path,pin):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pin:
        raise ValueError(f"{path.name}: fingerprint differs")
    return blob


def sources():
    m={"__file__":str(RECOVER),"__name__":"fixed_source"}
    exec(compile(checked(RECOVER,RECOVER_SHA),str(RECOVER),"exec"),m)
    return m


def phot_frame(frame,row,position,photo,psf,mask,ref_scope):
    a,dq,wcs,_=frame
    model=psf["width"](np.where(dq==0,a,np.nan),wcs,position,0)
    center=wcs.pixel_to_world(*model["centroidXY"])
    native=photo["measure"](frame,center,RADII)
    if not all(r["eligibleForPhotometricComparison"] for r in native):
        raise ValueError("Insufficient DQ-zero or flux support")
    ref_scope["SOURCE"]=center
    stamp=mask["load_short"](None,row,1,lambda _d,_r:frame)
    return stamp,np.asarray(model["covarianceSkyArcsec2"]),center,native


def aperture(stamp, idx):
    w=stamp["weights"][idx+1]
    sel=stamp["valid"]&(w>0)
    coverage=float(w[sel].sum()/w.sum())
    if coverage<.995:
        raise ValueError("Insufficient common-PSF aperture coverage")
    return float(w[sel]@stamp["intensity"][sel])


def run():
    core=sources()
    photo,psf,align,wing,gaussian,mask,calcode=(core["program"](x) for x in
        ("photometry","psf","align","wing","gaussian","mask","calibrationCode"))
    cat=json.loads(checked(CAT,CAT_SHA))
    observed=json.loads(checked(BRIGHT,BRIGHT_SHA))
    candidate={tuple(r["rawXY1Based"]):r for r in observed["candidates"] if r.get("detectedInBothPoses")}
    picked={}
    for s in cat["sources"]:
        dr4=s["dr4"]
        if dr4["photVariableFlag"]=="NON_VARIABLE":
            r=candidate[tuple(s["rawXY1Based"])]
            picked[dr4["sourceId"]]=(SkyCoord(*r["skyDegrees"],unit="deg"),not dr4["neighborsWithinAperture"])
    assert len(picked)==2 and sum(x[1] for x in picked.values())==1
    selected=calcode["candidates"](core["read"]("catalog")[1])
    cal=json.loads(core["read"]("calibration")[1])
    train,held=set(cal["trainingSourceIds"]),set(cal["holdoutSourceIds"])
    rows={r["observation"]:r for r in json.loads(core["read"]("detectors")[1])["observations"]}
    refs=[r["observation"] for r in cal["shortExposures"]]
    proxy=core["C"]
    cache={}
    for name in [proxy,*refs]:
        frame=photo["prepare"](core["DETECTORS"],rows[name])
        stellar=align["stars_measure"](frame,selected,photo,psf)
        measured={}
        for sid,(point,_) in picked.items():
            try:
                measured[sid]=phot_frame(frame,rows[name],point,photo,psf,mask,mask)
            except ValueError as exc:
                measured[sid]=str(exc)
        cache[name]=(stellar,measured)
    cases=[]
    for short in refs:
        fit=align["estimate"](cache[short][0],cache[proxy][0],train,held)
        scales=[r["scale"] for r in fit["photometry"]]
        for sid,(point,isolated) in picked.items():
            entry={"sourceId":sid,"sourceIsolatedInGaiaAperture":isolated,"short":short,"long":proxy}
            a,b=(cache[name][1][sid] for name in (short,proxy))
            if isinstance(a,str) or isinstance(b,str):
                cases.append(entry|{"failureShort":a if isinstance(a,str) else None,
                                    "failureLong":b if isinstance(b,str) else None})
                continue
            sa,pa,xa,fa=a
            sb,pb,xb,fb=b
            gap=float(xa.separation(xb).arcsec)
            if gap>.5:
                cases.append(entry|{"failure":"Fitted centroids differ by more than 0.5 arcsec",
                                    "centroidSeparationArcsec":gap})
                continue
            v=max(np.linalg.eigvalsh(pa)[-1],np.linalg.eigvalsh(pb)[-1])+.015
            k=v*np.eye(2)
            aa,_=wing["broaden"](sa,k-pa,gaussian["kernel"],xa)
            bb,_=wing["broaden"](sb,k-pb,gaussian["kernel"],xb)
            results=[]
            for idx,radius in enumerate(RADII):
                try:
                    left,right=aperture(aa,idx),aperture(bb,idx)
                    if min(left,right)<=0:
                        raise ValueError("Nonpositive flux after PSF matching")
                    results.append({"radiusArcsec":radius,
                                    "nativeDifference":fb[idx]["netFluxPerSecond"]/(fa[idx]["netFluxPerSecond"]*scales[idx])-1,
                                    "commonPsfDifference":right/(left*scales[idx])-1,
                                    "heldStarScaleResiduals":fit["photometry"][idx]["holdoutFractionalResiduals"]})
                except ValueError as exc:
                    results.append({"radiusArcsec":radius,"failure":str(exc)})
            cases.append(entry|{"centroidSeparationArcsec":gap,"fwhmArcsec":float(np.sqrt(8*np.log(2)*v)),
                                "phaseScaleFromNativeStellarApertures":scales,"results":results})
    assert len(cases)==12
    return {"schema":"BKL046_SMP31_NONVARIABLE_BRIGHT_CONTROLS_PSF_TRANSFER_V1",
            "sourceBrightCatalogSha256":CAT_SHA,"sourceImageCandidatesSha256":BRIGHT_SHA,
            "shortCount":len(refs),"sameLongExposureAllCases":True,"commonPSFOnBrightControlApertures":True,
            "comparisonScaleReestimatedFromFainterNativeApertures":True,"stellarVariabilityDuringPosesMeasured":False,
            "absoluteLinearityQualified":False,"scientificClosure":False,"cases":cases}


if __name__=="__main__":
    with Path(sys.argv[1]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(run(),out,indent=2,allow_nan=False)
        out.write("\n")
