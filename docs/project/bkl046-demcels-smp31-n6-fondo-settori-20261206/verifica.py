"""Test the N6 background sensitivity to direction on the same sky annulus."""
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
SECTORS = ("east","west","north","south")


def read(name):
    data=(PRIOR/name).read_bytes()
    if sha256(data).hexdigest()!=PINS[name]:
        raise ValueError(f"{name}: fingerprint differs")
    return data


def background(stamp,center):
    east,north=center.spherical_offsets_to(stamp["sky"])
    east,north=east.arcsec,north.arcsec
    annulus=(stamp["r"]>=5)&(stamp["r"]<=7)
    by_direction=dict(east=east>=0,west=east<0,north=north>=0,south=north<0)
    estimates={}
    for name,direction in by_direction.items():
        subset=annulus&direction
        valid=subset&stamp["valid"]
        n=int(valid.sum())
        if n<200 or n<.90*int(subset.sum()):
            estimates[name]=dict(failure="Insufficient valid background pixels",n=n)
        else:
            estimates[name]=dict(offset=float(np.median(stamp["intensity"][valid])),n=n)
    return estimates


def variants(fits,frames,image_rows,target,mask,wing,gaussian):
    windows={
        e:core["paired_stamp"](frames[e],center,covariance,target,mask,wing,gaussian,image_rows[e])
        for e,(center,covariance,_) in fits.items()
    }
    backgrounds={e:background(windows[e][0], fits[e][0]) for e in windows}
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
            for direction in SECTORS:
                a,b=(backgrounds[e][direction] for e in (core["SHORT"],core["LONG"]))
                row=dict(backgroundShort=a,backgroundLong=b)
                if "offset" not in a or "offset" not in b:
                    rows[direction]=row|dict(failure="Insufficient background support")
                    continue
                left=short[1]-a["offset"]*short[3]
                right=long[1]-b["offset"]*long[3]
                if min(left,right)<=0:
                    rows[direction]=row|dict(failure="Nonpositive measured flux")
                    continue
                rows[direction]=row|dict(commonPsfRatio=right/left)
            outcomes.append(dict(radiusArcsec=radius,nativeRatio=long[0]/short[0],commonPsfRatio=long[1]/short[1],
                supportShort=short[2],supportLong=long[2],sectorVariants=rows))
        except ValueError as exc:
            outcomes.append(dict(radiusArcsec=radius,failure=str(exc)))
    return outcomes


def execute():
    global core
    script=PRIOR/"verifica.py"
    core={"__name__":"fixed_source","__file__":str(script)}
    exec(compile(read("verifica.py"),str(script),"exec"),core)
    prior=json.loads(read("riscontro.json"))
    core["matched_ratios"]=variants
    base=core["run"]()
    assert base["summary"]==prior["summary"]
    assert base["calibratorScalesFromIdenticalCoverageRule"]==prior["calibratorScalesFromIdenticalCoverageRule"]
    keys=("whole",*SECTORS)
    summary={}
    for idx,radius in enumerate(core["RADII"]):
        eligible=[]
        for entry in base["sources"]:
            out=entry["outcomes"][idx]
            sectors=out.get("sectorVariants",{})
            if sectors and all("commonPsfRatio" in sectors[k] for k in SECTORS):
                eligible.append((entry,dict(whole=out["commonPsfRatio"])|
                                 {k:sectors[k]["commonPsfRatio"] for k in SECTORS}))
        training=[ratios for entry,ratios in eligible if entry["cohort"]=="training"]
        if len(training)<3:
            raise ValueError("Insufficient independent training stars with all sectors")
        scales={key:median(row[key] for row in training) for key in keys}
        samples={name:[] for name in ("training","held","bright","gaiaScreened")}
        for entry,ratios in eligible:
            residuals={key:ratios[key]/scales[key]-1 for key in keys}
            entry["outcomes"][idx]["normalizedOnAllSectorsSupport"]=residuals
            samples[entry["cohort"]].append(residuals)
            if entry.get("gaiaScreen"):
                samples["gaiaScreened"].append(residuals)
        groups={}
        for name,rows in samples.items():
            spans=[max(r[k] for k in SECTORS)-min(r[k] for k in SECTORS) for r in rows]
            groups[name]=dict(bySector={k:core["summarize"](rows,k) for k in keys},
                sectorSpanMedian=median(spans) if spans else None,
                sectorSpanMax=max(spans) if spans else None,
                sameNegativeDirectionInAllSectors=sum(max(r[k] for k in SECTORS)<0 for r in rows))
        summary[str(radius)]=dict(scales=scales,groups=groups)
    return dict(schema="BKL046_SMP31_N6_SHARED_PSF_BACKGROUND_SECTORS_V1",pins=PINS,
                originalPhotometricSummaryReproduced=True,annulusArcsec=[5,7],apertureMinCoverage=.995,
                sectorMinValidPixels=200,sectorMinCoverage=.90,sharedSupportAcrossSectors=True,
                sectorsOverlap=True,physicalDetectorLinearityQualified=False,scientificClosure=False,
                summary=summary,sources=base["sources"])


if __name__=="__main__":
    data=execute()
    with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(data,out,indent=2,allow_nan=False)
        out.write("\n")
