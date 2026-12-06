"""Compare M42 affine Square photometry against the frozen Gaia DR4 flux reference."""
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).parent.parent
AFFINE=ROOT/"BKL046-CFA-M42-Square-affine-flusso-20261206/verifica.py"
AFFINE_SHA="ddbc813ab2338415d30a78afe005ddc4df146658e3e3de4a89a98be0e1f1e00e"
GAIA=ROOT/"BKL046-M42-GaiaDR4-Canon40D-Square-20261205/verifica.py"
GAIA_SHA="b656ed269e5bebe21f9c989808ac27d138c9b83199b633b4290bc2e14d6634ce"
CATALOGS=ROOT/"BKL046-M42-riferimenti-fotometrici-esterni-20261205/riscontro.json"
CATALOGS_SHA="f18560ca773756e1491077d1ff063358e700a5ce613b9be837e3444bd3ee575e"


def read(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"{path.name}: fingerprint differs")
    return content


def science(reference, other_catalogs):
    def measure(np, cube, aperture, sky, held, ids):
        projected,errors,nonvariable=reference(np)
        names=list(cube)
        shared=np.logical_and.reduce([pair[1][:,1]>1e-14 for pair in cube.values()])
        rows=[]
        for i in range(len(ids)):
            row={"sourceId":ids[i],"cohort":"held" if held[i] else "fit"}
            if not nonvariable[i]:
                rows.append(row|{"exclusion":"Gaia DR3 marks the source variable"})
                continue
            crop=shared[i]&aperture
            bg=shared[i]&sky
            if crop.sum()<.98*aperture.sum() or bg.sum()<.98*sky.sum():
                rows.append(row|{"exclusion":"Common aperture or sky support below 98%"})
                continue
            obs=[]
            for flux,weight in cube.values():
                sample=flux[i,1,crop]/weight[i,1,crop]
                background=np.median(flux[i,1,bg]/weight[i,1,bg])
                obs.append(float((sample-background).sum()*.25))
            if any(not np.isfinite(x) or x<=0 for x in obs):
                rows.append(row|{"exclusion":"Nonpositive or nonfinite matched flux"})
                continue
            rows.append(row|{"rawMagnitudeOffsets":(2.5*np.log10(projected[i]/np.asarray(obs))).tolist(),
                             "gaiaModelRandomErrorMag":float(2.5/np.log(10)*errors[i]/projected[i])})
        training=[r for r in rows if "rawMagnitudeOffsets" in r and r["cohort"]=="fit"]
        testing=[r for r in rows if "rawMagnitudeOffsets" in r and r["cohort"]=="held"]
        if (len(training),len(testing))!=(16,21):
            raise ValueError("Frozen Gaia photometry cohort or common support differs")
        train=np.asarray([r["rawMagnitudeOffsets"] for r in training])
        held_data=np.asarray([r["rawMagnitudeOffsets"] for r in testing])
        zp=np.median(train,axis=0)
        residual=held_data-zp
        omit=np.stack([np.median(np.delete(train,i,axis=0),axis=0) for i in range(len(train))])
        tests=np.asarray([np.quantile(np.abs(held_data-offset),.9,axis=0) for offset in omit])
        variants={}
        comparisons={}
        for i,name in enumerate(names):
            r=residual[:,i]
            variants[str(name)]={"zeroPointMag":float(zp[i]),
                                 "medianAbsHeldMag":float(np.median(np.abs(r))),
                                 "p90AbsHeldMag":float(np.quantile(np.abs(r),.9))}
        design_groups=(("affineAt0p7",(.7,"fullAffine"),(.7,"centerOnly")),
                       ("affineAt1p0",(1.,"fullAffine"),(1.,"centerOnly")),
                       ("pixfracUnderAffine",(.7,"fullAffine"),(1.,"fullAffine")),
                       ("pixfracUnderCenterOnly",(.7,"centerOnly"),(1.,"centerOnly")))
        for key,a,b in design_groups:
            a,b=names.index(a),names.index(b)
            r1,r2=residual[:,a],residual[:,b]
            delta=tests[:,a]-tests[:,b]
            comparisons[key]={
                "heldImproved":int(np.count_nonzero(np.abs(r1)<np.abs(r2))),
                "maximumPairedResidualChangeMag":float(np.max(np.abs(r1-r2))),
                "deltaP90AbsoluteMag":float(np.quantile(np.abs(r1),.9)-np.quantile(np.abs(r2),.9)),
                "leaveOneCalibrationStarDeltaP90RangeMag":[float(delta.min()),float(delta.max())],
            }
        apass=other_catalogs["acceptanceRadiiArcsec"]["1"]
        assert apass["train"]==0 and apass["held"]==3 and other_catalogs["ps1WithinOneArcsec"]==0
        return {"variants":variants,"contrasts":comparisons,"commonCalibrationStars":len(training),
                "commonHeldStars":len(testing),"catalogSources":rows,
                "gaiaRandomErrorP90Mag":float(np.quantile([r["gaiaModelRandomErrorMag"] for r in testing],.9)),
                "passbandFromPublishedCanon40DLaboratoryResponse":True,
                "actualInstrumentAndOpticalResponseMeasured":False,
                "apassAcceptedCalibrationStars":apass["train"],"apassAcceptedHeldStars":apass["held"],
                "panStarrsAcceptedPairsAtOneArcsec":other_catalogs["ps1WithinOneArcsec"]}
    return measure


def main():
    g={"__file__":str(GAIA),"__name__":"fixed_gaia_response"}
    exec(compile(read(GAIA,GAIA_SHA),str(GAIA),"exec"),g)
    observe=science(g["reference"],json.loads(read(CATALOGS,CATALOGS_SHA)))
    source=read(AFFINE,AFFINE_SHA).decode().replace("\r\n","\n")
    for before,after in (
        ("    targets=np.flatnonzero(held)","    targets=np.arange(len(ids))"),
        ("BKL046_M42_SQUARE_FULL_AFFINE_APERTURE_FLUX_V1","BKL046_M42_SQUARE_FULL_AFFINE_GAIA_REFERENCE_V1"),
        ('"report_flux":report_flux,"EXACT_KERNEL":geometry',
         '"report_flux":observe_gaia,"EXACT_KERNEL":geometry'),
    ):
        if source.count(before)!=1:
            raise ValueError("Affine photometry hook differs")
        source=source.replace(before,after)
    m={"__file__":str(AFFINE),"__name__":"fixed_affine_raw_flux","observe_gaia":observe}
    exec(compile(source,str(AFFINE),"exec"),m)
    m["main"]()


if __name__=="__main__":
    main()
