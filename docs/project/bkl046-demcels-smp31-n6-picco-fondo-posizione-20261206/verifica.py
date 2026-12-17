"""Test whether a peak-count trend survives background and position controls in the N6 pair."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

INPUTS={
    "raw":("N6-controlli-luminosi","a5df6d0edeb79ea20f12f87d53d95761cb32b5b8dca960b9b3c455fc336d1e69"),
    "gaia":("N6-Gaia","4ec237f291e96caa1dade9d8d10224ab994ba21474c28799113efae984e68669"),
    "annuli":("N6-fondo-aperture","1c76562e9a1df1a699fcd526368cdf4766d4b0b750c07dc1b9d3bcc6f27f5eb3"),
}


def read(root):
    result={}
    for name,(slug,pin) in INPUTS.items():
        p=root/f"BKL046-DeMCELS-SMP31-{slug}-20261206"/"riscontro.json"
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=pin:
            raise ValueError(f"{name}: archival input changed")
        result[name]=json.loads(raw)
    return result


def robust_slope(peak,values,np):
    slopes=[(values[j]-values[i])/(peak[j]-peak[i])
            for i,j in combinations(range(len(values)),2) if peak[j]!=peak[i]]
    return float(np.median(slopes)) if slopes else None


def fit(covariates,values,np):
    coeff,_,rank,_=np.linalg.lstsq(covariates,values,rcond=None)
    if rank!=covariates.shape[1]:
        raise ValueError("Detector covariate matrix is rank deficient")
    return coeff


def models(xy,peak,values,np):
    position=np.column_stack((np.ones(len(values)),xy))
    full=np.column_stack((position,peak))
    ordinary=float(fit(full,values,np)[-1])
    one_removed=[float(fit(full[np.arange(len(values))!=i],values[np.arange(len(values))!=i],np)[-1])
                 for i in range(len(values))]
    center=np.median(xy,axis=0)
    quadrant=(xy[:,0]>=center[0]).astype(int)+2*(xy[:,1]>=center[1]).astype(int)
    baseline_errors=[]
    full_errors=[]
    spatial_slopes=[]
    for group in np.unique(quadrant):
        hold=quadrant==group
        remain=~hold
        if remain.sum()<8:
            continue
        baseline_errors.extend(abs(position[hold]@fit(position[remain],values[remain],np)-values[hold]))
        coeff=fit(full[remain],values[remain],np)
        full_errors.extend(abs(full[hold]@coeff-values[hold]))
        spatial_slopes.append(float(coeff[-1]))
    return {"descriptiveTheilSen":robust_slope(peak,values,np),
            "linearTrendAdjustedForDetectorXY":ordinary,
            "leaveOneSourceAdjustedSlopeSpan":[min(one_removed),max(one_removed)],
            "leaveOneQuadrantAdjustedSlopes":spatial_slopes,
            "forecastedQuadrantSamples":len(full_errors),
            "quadrantMedianAbsErrorPositionOnly":float(np.median(baseline_errors)),
            "quadrantMedianAbsErrorPositionAndPeak":float(np.median(full_errors)),
            "medianDifference":float(np.median(values))}


def run(root,np):
    content=read(root)
    raw={tuple(row["rawXY1Based"]):row for row in content["raw"]["candidates"]}
    matched={row["sourceId"]:row for row in content["gaia"]["sources"]}
    assert len(raw)==len(matched)==24 and all(row["uniqueGaiaMatch"] for row in matched.values())
    calibrations=content["annuli"]
    assert calibrations["phasePsf"] is not None and calibrations["originalPhotometricSummaryReproduced"]
    result={}
    for radius,n in ((2.5,23),(3.5,21)):
        rows=[]
        for row in calibrations["sources"]:
            if row["cohort"]!="bright":
                continue
            identity=matched[row["sourceId"]]
            peak=raw[tuple(identity["rawXY1Based"])]
            if identity["peakFractionOfThreshold"]!=peak["peakFractionOfThreshold"]:
                raise ValueError("Mismatch linking catalogue to detector counts")
            measurements=[value["onAllAnnuliSupport"] for value in row["outcomes"]
                          if value.get("radiusArcsec")==radius and "onAllAnnuliSupport" in value]
            if not measurements:
                continue
            assert len(measurements)==1
            rows.append((identity,peak,measurements[0]))
        assert len(rows)==n
        peak=np.array([row[1]["peakFractionOfThreshold"] for row in rows])
        p=10*(peak-np.median(peak))
        xy=np.array([row[0]["rawXY1Based"] for row in rows],dtype=float)/1000
        medians={}
        for annulus in ("4–5.5","5–7","6–8"):
            y=100*np.array([row[2][annulus] for row in rows])
            medians[annulus]=models(xy,p,y,np)
        result[str(radius)]={"onAllAnnuliSupport":n,"rawPeakFractionRange":[float(peak.min()),float(peak.max())],
                             "annuli":medians}
    return result


def main():
    root,runtime,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    report=dict(schema="BKL046_SMP31_N6_PEAK_BACKGROUND_SPATIAL_SENSITIVITY_V1",
                pins={key:pin for key,(_,pin) in INPUTS.items()},scope="one 800 s/30 s exposure pair",
                slopeUnits="percentage points per increase of 0.10 in raw peak/saturation threshold",
                usesIndependentPhysicalExposuresForValidation=False,slopeCausalInterpretation=False,
                detectorLinearityQualified=False,scientificClosure=False,apertures=run(root,np))
    with out.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")


if __name__=="__main__":
    main()
