"""Propagate the frozen Canon 40D response-shift scenarios through the M42 Gaia comparison."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).parent.parent
REFERENCE=ROOT/"BKL046-M42-GaiaDR4-Canon40D-Square-20261205/verifica.py"
REFERENCE_SHA="b656ed269e5bebe21f9c989808ac27d138c9b83199b633b4290bc2e14d6634ce"
COHORT=ROOT/"BKL046-CFA-M42-originali-controllo-20261204/dettaglio-fotometria-gaia.json"
COHORT_SHA="00a1890bcb331af2510af5f1afff78e291ed6b77d7762c9400c09b2b80d6a676"
PHOTOMETRY=ROOT/"BKL046-CFA-M42-Square-affine-Gaia-20261206/riscontro.json"
PHOTOMETRY_SHA="c1fbaa74d9089be513de444a8abe88e0ab7b54b8bab21e8c3260cbc169bd380a"
SHIFTS=(0,-10,10)


def read(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"{path.name}: fingerprint differs")
    return content


def run(np):
    catalog=json.loads(read(PHOTOMETRY,PHOTOMETRY_SHA))["results"]
    cohort=json.loads(read(COHORT,COHORT_SHA))
    source=read(REFERENCE,REFERENCE_SHA).decode()
    recipe='tool["project"](np,wavelength,flux,error,corr,green,0)'
    if source.count(recipe)!=1:
        raise ValueError("Frozen Gaia-response integration anchor differs")
    source=source.replace(recipe,'tool["project"](np,wavelength,flux,error,corr,green,SHIFT_NM)')
    refs={"__name__":"fixed_gaia_reference","__file__":str(REFERENCE)}
    exec(compile(source,str(REFERENCE),"exec"),refs)
    code=refs["reference"]

    rows=catalog["catalogSources"]
    assert [r["sourceId"] for r in rows]==cohort["sourceIds"]
    assert catalog["commonCalibrationStars"]==16 and catalog["commonHeldStars"]==21
    fit=np.asarray([r["cohort"]=="fit" and "rawMagnitudeOffsets" in r for r in rows])
    held=np.asarray([r["cohort"]=="held" and "rawMagnitudeOffsets" in r for r in rows])
    offsets=np.asarray([r.get("rawMagnitudeOffsets",[0.]*4) for r in rows])
    modes=list(catalog["variants"])
    slots={ast.literal_eval(name):i for i,name in enumerate(modes)}
    tests=(("affineAt0p7",(.7,"fullAffine"),(.7,"centerOnly")),
           ("affineAt1p0",(1.,"fullAffine"),(1.,"centerOnly")),
           ("pixfracUnderAffine",(.7,"fullAffine"),(1.,"fullAffine")),
           ("pixfracUnderCenterOnly",(.7,"centerOnly"),(1.,"centerOnly")))
    summary={}
    nominal_integral=None
    nominal_residual=None
    for shift in SHIFTS:
        refs["SHIFT_NM"]=shift
        integral,sigma,nonvariable=code(np)
        assert np.array_equal(nonvariable,fit|held)
        if shift==0:
            nominal_integral=integral
        response_delta=2.5*np.log10(integral/nominal_integral)
        assumed=offsets+response_delta[:,None]
        zp=np.median(assumed[fit],axis=0)
        data=assumed[held]
        residual=data-zp
        if shift==0:
            nominal_residual=residual
        l1=np.abs(residual)
        med=np.median(l1,axis=0)
        p90=np.quantile(l1,.9,axis=0)
        refs_no_star=[np.median(np.delete(assumed[fit],i,axis=0),axis=0) for i in range(fit.sum())]
        omission=np.stack([np.quantile(np.abs(data-ref),.9,axis=0) for ref in refs_no_star])
        metrics={}
        for i,k in enumerate(modes):
            metrics[k]={"zeroPointMag":float(zp[i]),"medianAbsHeldMag":float(med[i]),"p90AbsHeldMag":float(p90[i]),
                        "maxPairedResidualChangeFromNominalMag":float(np.max(np.abs(residual[:,i]-nominal_residual[:,i])))}
            if shift==0:
                assert all(metrics[k][field]==v for field,v in catalog["variants"][k].items())
        by_test={}
        for label,a,b in tests:
            i,j=slots[a],slots[b]
            chosen=omission[:,i]-omission[:,j]
            by_test[label]={"deltaP90AbsoluteMag":float(p90[i]-p90[j]),
                           "heldImproved":int(np.count_nonzero(l1[:,i]<l1[:,j])),
                           "leaveOneCalibrationStarDeltaP90RangeMag":[float(chosen.min()),float(chosen.max())]}
            if shift==0:
                assert all(by_test[label][field]==catalog["contrasts"][label][field] for field in by_test[label])
        similarity=np.max(np.abs((residual[:,1]-residual[:,0])-(nominal_residual[:,1]-nominal_residual[:,0])))
        summary[str(shift)]={"variants":metrics,"contrasts":by_test,
                             "gaiaRandomErrorP90Mag":float(np.quantile(2.5/np.log(10)*sigma[held]/integral[held],.9)),
                             "centeredPairedResidualDifferenceShiftBoundMag":float(similarity)}
    return {"schema":"BKL046_M42_AFFINE_SQUARE_GAIA_RESPONSE_SENSITIVITY_V1",
            "sourcePhotometrySha256":PHOTOMETRY_SHA,"referenceCodeSha256":REFERENCE_SHA,
            "commonCalibrationStars":int(fit.sum()),"commonHeldStars":int(held.sum()),
            "nominalReproducesArchivedMetricsExactly":True,"rawFluxReprocessed":False,
            "casesByWavelengthShiftNm":summary,"shiftIsSensitivityNotMeasuredThroughput":True,
            "physicalThroughputCalibrated":False,"pixInsightStarted":False,"scientificClosure":False}


if __name__=="__main__":
    sys.path.insert(0,str(Path(sys.argv[1])))
    import numpy as np
    report=run(np)
    with Path(sys.argv[2]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
