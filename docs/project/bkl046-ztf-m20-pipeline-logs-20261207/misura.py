"""Extract per-quadrant pipeline sky and noise metrics for the fixed ZTF cohort."""
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import re
import sys

ACQUISITION = "75da6f5e5e2173ddebbab9c56409029c8e78267003162f9c126cfc94872df681"
PLAN = "22d4d6bb53d0d2459a9f8558c6601e90e8d816fe317e6498435948734164fea3"
LOCAL = "2ccd005582bee2672fc1835d3e56f3be355e43878b030e63981f8de8fd2b3304"
BRIGHT = "20180622292558"
NUMBER = r"([-+]?\d+(?:\.\d+)?(?:[Ee][-+]?\d+)?)"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def raw(path,pin,size=None):
    value=path.read_bytes()
    require(sha256(value).hexdigest()==pin and (size is None or len(value)==size),f"Pin differs: {path.name}")
    return value


def exact(text, pattern):
    hits=list(re.finditer(pattern,text))
    require(len(hits)==1,"Processing log datum is absent or ambiguous: "+pattern)
    return hits[0]


def undo_correction(y,a,b):
    term=1-y*b
    discriminant=term**2-4*a*y*y
    require(term>0 and discriminant>0,"Invalid correction domain")
    x=2*y/(term+sqrt(discriminant))
    require(x>0 and 1-a*x*x>0 and abs(x/(1+b*x+a*x*x)-y)<1e-8,"Correction check failed")
    return x


def extract(text,ccd,ref):
    identity=exact(text,r"(?m)^inpquadimg\s*=\s*(\S+)$").group(1).split("/")[-1]
    require(identity==f"ztf_{ref}_000282_zr_c{ccd:02d}_o_q1.fits","Original exposure name differs")
    factor=exact(text,rf"applying linearity correction to CCDID={ccd}, AMP_ID=0 \(QID=1\) with quadratic model coefficients: A\s*=\s*{NUMBER};\s*B\s*=\s*{NUMBER}")
    level=exact(text,rf"global image median of good pixels\s*=\s*{NUMBER}")
    require(factor.start()<level.start(),"Unexpected median calculation stage")
    spread=exact(text,rf"min,median,75-percentile values of partitioned sigmas\s*=\s*{NUMBER},\s*{NUMBER},\s*{NUMBER}\s*DN")
    starflat=exact(text,r"(?m)^inploflat\s*=\s*(\S+)$").group(1).split("/")[-1]
    a,b=map(float,factor.groups())
    y=float(level.group(1))
    noise=list(map(float,spread.groups()))
    require(y>0 and 0<noise[0]<=noise[1]<=noise[2],"Unexpected sky noise statistic")
    return dict(correctedSkyMedianDn=y,partitionRmsMinMedianP75Dn=noise,linearityCoefficients=[a,b],
                inferredPrelinearitySkyMedianDn=undo_correction(y,a,b),starflatFile=starflat)


def main(root,local_path,output):
    acquisition=json.loads(raw(root/"acquisizione-log.json",ACQUISITION))
    require(acquisition["selectedPlanSha256"]==PLAN and len(acquisition["items"])==16,"Unexpected cohort")
    local=json.loads(raw(local_path,LOCAL))
    extracted={}
    for row in acquisition["items"]:
        obs,ccd=row["exposure"],row["ccd"]
        log=raw(root/row["file"],row["sha256"],row["bytes"]).decode("ascii")
        extracted.setdefault(str(ccd),{})[obs]=extract(log,ccd,obs)
    comparisons = {}
    for ccd,series in extracted.items():
        bright=series[BRIGHT]
        contrasts={}
        for obs,control in series.items():
            if obs==BRIGHT:
                continue
            observed=bright["correctedSkyMedianDn"]-control["correctedSkyMedianDn"]
            inferred=bright["inferredPrelinearitySkyMedianDn"]-control["inferredPrelinearitySkyMedianDn"]
            pair=dict(observedMedianDifferenceDn=observed,inferredPrelinearityMedianDifferenceDn=inferred,
                      changeFromLinearityFormulaDn=observed-inferred,
                      pipelineMedianPartitionVarianceRatio=(bright["partitionRmsMinMedianP75Dn"][1]/control["partitionRmsMinMedianP75Dn"][1])**2,
                      sameStarflatFile=bright["starflatFile"]==control["starflatFile"])
            cutout=local["ccds"][ccd].get(obs)
            if cutout and cutout["qualified"]:
                pair["pairedCutoutLag1VarianceRatios"]=[cutout["estimates"][axis]["medianObservedVarianceRatio"]
                                                        for axis in ("horizontalLag1","verticalLag1")]
            contrasts[obs]=pair
        comparisons[ccd]=contrasts
    outcome=dict(schema="BKL046_ZTF_PIPELINE_BACKGROUND_AND_LINEARITY_SCREEN_V1",
                 acquisitionSha256=ACQUISITION,localNoiseReportSha256=LOCAL,brightExposure=BRIGHT,
                 logStatistics=extracted,comparisons=comparisons,
                 rawPixelsReprocessed=False,uncertaintyMapsCompared=False,scientificClosures=0,nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(outcome,writer,sort_keys=True,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
