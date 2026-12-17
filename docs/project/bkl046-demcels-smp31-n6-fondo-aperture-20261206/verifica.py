"""Measure background-annulus sensitivity with the pinned common-PSF N6 apertures."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,sys.argv[1])
import numpy as np

ROOT = Path(__file__).parent.parent
PRIOR = ROOT/"BKL046-DeMCELS-SMP31-N6-PSF-20261206"
PINS = {
    "verifica.py": "70a411e36b6807f77a0134fc984cf69c4d1d1575a6ca392963143aab3dc312e7",
    "riscontro.json": "91e135e28c097836283a579788b4405fb3f76785a89e7938a2c4f7fbf034c753",
}
ANNULI = ((4.,5.5),(5.,7.),(6.,8.))
BASE = "5–7"


def check(name):
    data=(PRIOR/name).read_bytes()
    if sha256(data).hexdigest()!=PINS[name]:
        raise ValueError(f"{name}: fingerprint differs")
    return data


def background(stamp, inner, outer):
    region=(stamp["r"]>=inner)&(stamp["r"]<=outer)
    good=region&stamp["valid"]
    n=int(good.sum())
    if n<400 or n<.90*int(region.sum()):
        raise ValueError("Insufficient DQ-zero background support")
    return float(np.median(stamp["intensity"][good])),n


def variants(fits,frames,image_rows,target,mask,wing,gaussian):
    windows={
        e:core["paired_stamp"](frames[e],center,covariance,target,mask,wing,gaussian,image_rows[e])
        for e,(center,covariance,_) in fits.items()
    }
    backgrounds={}
    for e,(stamp,_) in windows.items():
        by_annulus={}
        for inner,outer in ANNULI:
            key=f"{inner:g}–{outer:g}"
            try:
                offset,n=background(stamp,inner,outer)
                if key==BASE and abs(offset)>1e-10:
                    raise RuntimeError("Baseline background did not reproduce zero centred residual")
                by_annulus[key]=(0. if key==BASE else offset,n)
            except ValueError as exc:
                by_annulus[key]=str(exc)
        backgrounds[e]=by_annulus
    outcomes=[]
    for idx,radius in enumerate(core["RADII"]):
        try:
            values={}
            for e,(native,broadened) in windows.items():
                support=native["valid"]&broadened["valid"]
                initial,coverage=core["flux"](native,support,idx)
                smooth,_=core["flux"](broadened,support,idx)
                w=native["weights"][idx+1]
                area=float(w[support&(w>0)].sum())
                values[e]=(initial,smooth,coverage,area)
            short,long=(values[e] for e in (core["SHORT"],core["LONG"]))
            rows={}
            for inner,outer in ANNULI:
                key=f"{inner:g}–{outer:g}"
                a,b=(backgrounds[e][key] for e in (core["SHORT"],core["LONG"]))
                if isinstance(a,str) or isinstance(b,str):
                    rows[key]=dict(failure="Background support",short=a,long=b)
                    continue
                left_native,left_smooth=(short[i]-a[0]*short[3] for i in (0,1))
                right_native,right_smooth=(long[i]-b[0]*long[3] for i in (0,1))
                if min(left_native,left_smooth,right_native,right_smooth)<=0:
                    rows[key]=dict(failure="Nonpositive measured flux")
                    continue
                rows[key]=dict(nativeRatio=right_native/left_native,commonPsfRatio=right_smooth/left_smooth,
                               offsetShort=a[0],offsetLong=b[0],backgroundPixelsShort=a[1],
                               backgroundPixelsLong=b[1],effectiveAreaShort=short[3],effectiveAreaLong=long[3])
            if "failure" in rows[BASE]:
                raise ValueError(rows[BASE]["failure"])
            outcomes.append(dict(radiusArcsec=radius,nativeRatio=rows[BASE]["nativeRatio"],
                commonPsfRatio=rows[BASE]["commonPsfRatio"],supportShort=short[2],supportLong=long[2],
                backgroundVariants=rows))
        except ValueError as exc:
            outcomes.append(dict(radiusArcsec=radius,failure=str(exc)))
    return outcomes


def paired(rows, baseline, alternative):
    delta=[r[alternative]-r[baseline] for r in rows]
    if not delta:
        return {"n": 0}
    return dict(n=len(delta),medianChange=median(delta),maxAbsoluteChange=max(map(abs,delta)))


def execute():
    global core
    script=PRIOR/"verifica.py"
    core={"__name__":"fixed_source","__file__":str(script)}
    exec(compile(check("verifica.py"),str(script),"exec"),core)
    prior=json.loads(check("riscontro.json"))
    core["matched_ratios"]=variants
    base=core["run"]()
    assert base["summary"]==prior["summary"]
    assert base["singleTargetFwhmArcsec"]==prior["singleTargetFwhmArcsec"]
    assert base["calibratorScalesFromIdenticalCoverageRule"]==prior["calibratorScalesFromIdenticalCoverageRule"]
    keys=[f"{lo:g}–{hi:g}" for lo,hi in ANNULI]
    summaries={}
    for idx,radius in enumerate(core["RADII"]):
        eligible=[]
        for entry in base["sources"]:
            rows=entry["outcomes"][idx].get("backgroundVariants")
            if rows and all("failure" not in rows[key] for key in keys):
                eligible.append((entry,rows))
        training=[r for entry,r in eligible if entry["cohort"]=="training"]
        if len(training)<3:
            raise ValueError("Insufficient shared training support")
        scales={key:median(row[key]["commonPsfRatio"] for row in training) for key in keys}
        samples={name:[] for name in ("training","held","bright","gaiaScreened")}
        for entry,rows in eligible:
            residuals={key:rows[key]["commonPsfRatio"]/scales[key]-1 for key in keys}
            entry["outcomes"][idx]["onAllAnnuliSupport"]=residuals
            samples[entry["cohort"]].append(residuals)
            if entry.get("gaiaScreen"):
                samples["gaiaScreened"].append(residuals)
        summaries[str(radius)]=dict(scales=scales,cohorts={group:dict(
            statistics={key:core["summarize"](rows,key) for key in keys},
            changesVsBaseline={key:paired(rows,BASE,key) for key in keys if key!=BASE})
            for group,rows in samples.items()})
    return dict(schema="BKL046_SMP31_N6_SHARED_PSF_BACKGROUND_SENSITIVITY_V1",pins=PINS,
                originalPhotometricSummaryReproduced=True,annuliArcsec=ANNULI,phasePsf=base["singleTargetFwhmArcsec"],
                matchedSupportAcrossBackgroundVariants=True,apertureMinCoverage=.995,
                backgroundMinValidPixels=400,backgroundMinCoverage=.90,summary=summaries,sources=base["sources"],
                detectorLinearityQualified=False,scientificClosure=False)


if __name__=="__main__":
    data=execute()
    with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(data,out,indent=2,allow_nan=False)
        out.write("\n")
