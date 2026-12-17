"""Compare reconstructed truly saturated SMP31 frames with a separate measured 590.7 s exposure."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from astropy import units as u
import numpy as np

ROOT=Path(__file__).parent.parent
DETECTORS=ROOT/"BKL046-DeMCELS-SMP31-pose-individuali-20261206"
C="c4d_190108_080340"
PINS={
    "control":("BKL046-DeMCELS-SMP31-controllo-590s-20261206/verifica.py","a11449d2b9f89b57c6c9e2e72f5ebd82e8a8b92409d08fe0cf0995fe7606a446"),
    "align":("BKL046-DeMCELS-SMP31-scala-allineamento-stelle-20261206/verifica.py","a1d2291f4d3842d8df9482be58537d276b05df064673e51c5de091f22f92fd0f"),
    "wing":("BKL046-DeMCELS-SMP31-ali-native-20261206/verifica.py","964e7b5ef4b3d3cfdac3278ad7fbdf8fd75e61e9bf795add88677c55458d0eb5"),
    "calibration":("BKL046-DeMCELS-SMP31-calibrazione-pose-lunghe-20261206/riscontro.json","5da789d5a16efcaeed87b8177dd6dc90bb5ec89034f72583285e851dca5398e9"),
    "catalog":("BKL046-DeMCELS-nebulose-Gaia-veduta-20261206/LMC-SMP-31-gaia.csv","9ae4a38ecd64252a46882649bb48414bd8328c77eb3cc9d0b3615567d98c92f3"),
    "calibrationCode":("BKL046-DeMCELS-SMP31-calibrazione-pose-lunghe-20261206/verifica.py","3ce5d19cc3d7d59fdb41ae9d62c97d18ae704f020d7e0d8f67f8445950964874"),
    "psf":("BKL046-DeMCELS-N662-trasferimento-stellare-2D-20261206/misura-covarianze.py","bc39fce232626a7355280a559153f7f62620de3816b93e0cffa470f3fd199282"),
    "gaussian":("BKL046-DeMCELS-N662-trasferimento-stellare-2D-20261206/trasferisci.py","32c91786cfc2188b08e34a439da6e27d4d9a478eb6f705a763720ccf70136b26"),
    "photometry":("BKL046-DeMCELS-SMP31-fotometria-breve-20261206/misura.py","5784037834a7fc4d08176d0a069cfe2aa2fde1db09f61f43cc6b9a42ab7ecb6a"),
    "mask":("BKL046-DeMCELS-SMP31-recupero-maschere-reali-20261206/verifica.py","a4e877c8ba7cee9e41cc4821007fa85b3c0e5787ac5ea809a390c897045fd220"),
    "detectors":("BKL046-DeMCELS-SMP31-pose-individuali-20261206/riscontro.json","532194c15c22f6fb48262a9f007b8957b798ec124f6f72f791a784d4d07c6bbd"),
}


def read(key):
    rel,pin=PINS[key]
    file=ROOT/rel
    data=file.read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError(f"{key}: fingerprint differs")
    return file,data


def program(key):
    file,data=read(key)
    context={"__name__":"fixed_source","__file__":str(file)}
    exec(compile(data,str(file),"exec"),context)
    return context


def relative(np, data, reference, valid, weights):
    flags=valid&(weights>0)
    fraction=float(weights[flags].sum()/weights.sum())
    if fraction<.995:
        return {"supportFraction":fraction,"failure":"Insufficient shared support"}
    target=float(weights[flags]@data[flags])
    truth=float(weights[flags]@reference[flags])
    if truth<=0:
        return {"supportFraction":fraction,"failure":"Nonpositive external proxy"}
    return {"supportFraction":fraction,"recoveredPerSecond":target,
            "independentUnflaggedProxyPerSecond":truth,"fractionalDifference":target/truth-1}


def run():
    control,align,wing,cal_code,psf,g,photo,mask=(program(name) for name in
        ("control","align","wing","calibrationCode","psf","gaussian","photometry","mask"))
    cal=json.loads(read("calibration")[1])
    sel=cal_code["candidates"](read("catalog")[1])
    train,holdout=set(cal["trainingSourceIds"]),set(cal["holdoutSourceIds"])
    assert {name for name,_ in sel}==train|holdout
    rows={r["observation"]:r for r in json.loads(read("detectors")[1])["observations"]}
    assert rows[C]["exposureSeconds"]==590.7106
    refs={r["observation"] for r in cal["shortExposures"]}
    longs={r["observation"] for r in cal["longExposures"]}
    measurements={}
    for name in sorted({C}|refs|longs):
        frame=photo["prepare"](DETECTORS,rows[name])
        stamp=mask["load_short"](DETECTORS,rows[name],1,lambda _d,_r:frame)
        stars=align["stars_measure"](frame,sel,photo,psf)
        width,n=control["widths"](frame,sel,train,psf)
        x,y=stamp["firstPixel"]
        ny,nx=stamp["valid"].shape
        dq=frame[1][y:y+ny,x:x+nx].copy()
        measurements[name]=(stamp,stars,width,n,dq)
    c,cs,cw,cn,cd=measurements[C]
    assert np.all(cd[c["r"]<=3.5]==0)
    cases=[]
    archived_proxy=[]
    for long in cal["longExposures"]:
        name=long["observation"]
        target,stars,targetwidth,n,dq=measurements[name]
        mask_core=np.isin(dq,(3,4))
        assert np.any(mask_core&(target["r"]<=3.5))
        proxy_fit=align["estimate"](cs,stars,train,holdout)
        cp=proxy_fit["photometry"][0]["scale"]
        east,north=proxy_fit["shiftEastNorthArcsec"]
        proxy_sky=target["sky"].spherical_offsets_by(-east*u.arcsec,-north*u.arcsec)
        common_var=max(np.linalg.eigvalsh(targetwidth)[-1],np.linalg.eigvalsh(cw)[-1])+.015
        common_cov=common_var*np.eye(2)
        proxy,_=wing["broaden"](c,common_cov-cw,g["kernel"],mask["SOURCE"])
        projected,proxy_support=mask["project_template"](target|{"sky":proxy_sky},proxy)
        proxy_value=cp*projected
        proxy_valid=proxy_support&np.isfinite(proxy_value)
        archived_proxy.append({"long":name,"fwhmArcsec":float(np.sqrt(8*np.log(2)*common_var)),
                               "scale590ToLong":cp,"heldStellarScaleResidual":proxy_fit["photometry"][0]["holdoutFractionalResiduals"],
                               "centroidHoldoutMedianArcsecAfter":proxy_fit["centroidHoldoutMedianArcsecAfter"]})
        for candidate in long["shortReferences"]:
            if not candidate.get("positiveBroadeningOnlyCompatible") or "relativeFluxScale" not in candidate:
                continue
            short=candidate["reference"]
            src,ss,_,_,_=measurements[short]
            fit=align["estimate"](ss,stars,train,holdout)
            scale=fit["photometry"][0]["scale"]
            assert abs(scale/candidate["relativeFluxScale"]-1)<1e-12
            se,sn=fit["shiftEastNorthArcsec"]
            aligned_sky=target["sky"].spherical_offsets_by(-se*u.arcsec,-sn*u.arcsec)
            diff=np.asarray(candidate["differentialPsfSkyCovarianceArcsec2"])
            widened,_=wing["broaden"](src,diff,g["kernel"],mask["SOURCE"])
            tpl,available=mask["project_template"](target|{"sky":aligned_sky},widened)
            fill=mask_core&available
            valid=target["valid"]|fill
            fit_data=np.where(target["valid"],target["intensity"],np.where(fill,tpl*scale,0))
            restored,_=wing["broaden"](target|{"valid":valid,"intensity":fit_data},common_cov-targetwidth,
                                       g["kernel"],mask["SOURCE"])
            zero,_=wing["broaden"](target|{"valid":valid,"intensity":np.where(target["valid"],target["intensity"],0)},
                                   common_cov-targetwidth,g["kernel"],mask["SOURCE"])
            support=restored["valid"]&zero["valid"]&proxy_valid
            radii=[]
            for radius,w in zip(mask["RADII"],target["weights"],strict=True):
                radii.append({"radiusArcsec":radius,
                              "filled":relative(np,restored["intensity"],proxy_value,support,w),
                              "measuredPixelsOnly":relative(np,zero["intensity"],proxy_value,support,w),
                              "actualCoreMaskFraction":float(w[mask_core].sum()/w.sum())})
            cases.append({"long":name,"independent30SecondTemplate":short,"masksFillOnlyDQ3or4":True,
                          "observedCoreProxyUsedInTemplate":False,"radii":radii})
    assert len(cases)==17 and len(archived_proxy)==8
    return {"schema":"BKL046_SMP31_REAL_800S_SATURATION_WITH_590S_REFERENCE_V1","inputs":PINS,
            "proxy":C,"proxyExposureSeconds":rows[C]["exposureSeconds"],"proxyNativeCoreDQZero":True,
            "shortTemplates":len(refs),"longTargets":len(longs),"trainedOnNebularFlux":False,
            "absoluteLinearityQualified":False,"sameExposureGroundTruthAvailable":False,
            "scientificClosure":False,"proxyCalibrations":archived_proxy,"cases":cases}


if __name__=="__main__":
    with Path(sys.argv[1]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(run(),out,indent=2,allow_nan=False)
        out.write("\n")
