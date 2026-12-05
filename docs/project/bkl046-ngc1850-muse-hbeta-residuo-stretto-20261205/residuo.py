import hashlib
import itertools
import json
from pathlib import Path
import sys

import numpy as np


def pinned(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError(f"{path.name}: inconsistent SHA-256")
    return raw


def select_profiles(report,sid):
    by_role={r["role"]:r for r in report["results"]}
    roles=("earlier","later")
    measured={role:{
        source:{(row["aperturePixel"],tuple(row["annulusPixel"])):np.array(row["normalizedProfile"],dtype=float)
                for row in item.get("apertures",[]) if row["status"]=="MEASURED"}
        for source,item in by_role[role]["targets"].items()} for role in roles}
    common=set.intersection(*[{key for key,rows in measured[role].items() if len(rows)==4} for role in roles])
    assert sid in common and len(common)==5
    return by_role,measured,sorted(common-{sid})


def prepare(air,templates,plan):
    ref=plan["approximateAirLineCenterAngstrom"]
    lo,hi=plan["stellarFitWindowAirAngstrom"]
    both=(air>=lo)&(air<=hi)
    x=air[both]
    data=templates[both]
    if not np.all(np.isfinite(data)):
        raise ValueError("Non-finite control profile")
    centered=x-ref
    wings=(abs(centered)>plan["lineFitCoreExclusionHalfWidthAngstrom"])&(x>=lo+1)&(x<=hi-1)
    core=abs(centered)<=plan["lineFitCoreExclusionHalfWidthAngstrom"]
    if wings.sum()<12 or core.sum()<6:
        raise ValueError("Insufficient line support")
    return both,x,data,centered,wings,core


def tests(air,profile,template,plan,case):
    both,x,data,centered,wings,core=prepare(air,template,plan)
    flux=profile[both]
    if not np.isfinite(flux).all():
        raise ValueError("Non-finite target profile")
    matrices=[]
    for shift in plan["stellarShiftTrialAngstrom"]:
        aligned=np.interp(x-shift,x,data,left=data[0],right=data[-1])
        a=np.column_stack((np.ones(len(x)),centered/10,aligned-1))
        coeff=np.linalg.lstsq(a[wings],flux[wings],rcond=None)[0]
        if coeff[2]<=0:
            continue
        residual=flux-a@coeff
        matrices.append((float(np.sqrt(np.mean(residual[wings]**2))),shift,residual,coeff))
    if not matrices:
        return [case|dict(status="NO_POSITIVE_STELLAR_ABSORPTION_MODEL")]
    rms,shift,residual,coeff=min(matrices,key=lambda t:(t[0],abs(t[1]),t[1]))
    rows=[]
    for center, fwhm, constant in itertools.product(plan["narrowCenterPerturbationAngstrom"],
                                                    plan["narrowFwhmAngstrom"],plan["coreFitExtraConstant"]):
        vector=np.exp(-4*np.log(2)*((centered[core]-center)/fwhm)**2)
        vector/=vector.sum()*np.median(np.diff(x))
        model=np.column_stack((vector,np.ones_like(vector))) if constant else vector[:,None]
        fitted=np.linalg.lstsq(model,residual[core],rcond=None)[0]
        rows.append(case|dict(status="MEASURED",stellarShiftAngstrom=shift,stellarWingRms=rms,
                              stellarAbsorptionScale=float(coeff[2]),narrowCenterDeltaAngstrom=center,
                              narrowFwhmAngstrom=fwhm,coreConstant=constant,
                              signedNarrowResidualAngstrom=float(fitted[0])))
    return rows


def main():
    directory, aperture_path, deblend_path, output=map(Path,sys.argv[1:])
    plan_bytes=(directory/"piano.json").read_bytes()
    plan=json.loads(plan_bytes)
    aperture=json.loads(pinned(aperture_path,"d43b829331a2895fd759bcf5a00a3b919d785049a4c7b16a4ffc426edcf39f11"))
    deblend=json.loads(pinned(deblend_path,"4a21026fbb7c648aefc342064f5f04aef1dfd7c3e9781766247264fc30a54883"))
    target=plan["sourceId"]
    reports,measured,controls=select_profiles(aperture,target)
    separated={r["role"]:r for r in deblend["observations"]}
    cases=[]
    for role, sources in measured.items():
        air=np.array(reports[role]["wavelengthAirAngstrom"])
        for identity in [target,*controls]:
            training=[c for c in controls if c!=identity]
            for design, profile in sources[identity].items():
                template=np.median([sources[i][design] for i in training],axis=0)
                state=dict(role=role,sourceId=identity,mode="aperture",
                           training=training,aperturePixel=design[0],annulusPixel=design[1])
                cases.extend(tests(air,profile,template,plan,state))
        source_profiles=[]
        for identity in controls:
            source_profiles.append(np.median(list(sources[identity].values()),axis=0))
        template=np.median(source_profiles,axis=0)
        wavelengths=np.array(separated[role]["wavelengthAirAngstrom"])
        exact_indices=np.searchsorted(air,wavelengths)
        assert np.array_equal(air[exact_indices],wavelengths)
        for row in separated[role]["cases"]:
            if row["model"]!="target_plus_three_HST_neighbours" or row["status"]!="MEASURED":
                continue
            design={k:row[k] for k in ("fitRadiusArcsec","beta","backgroundDegree","nearestRadialDeltaArcsec")}
            case=dict(role=role,sourceId=target,mode="neighbours_separated",training=controls,model=design)
            cases.extend(tests(wavelengths,np.array(row["normalizedTargetProfile"]),template[exact_indices],plan,case))
    out=dict(schema="BKL046_MUSE_HBETA_EMPIRICAL_STELLAR_WING_SUBTRACTION_V1",
             planSha256=hashlib.sha256(plan_bytes).hexdigest(),controlIds=controls,
             starsRemovedFromBackgroundPhysically=False,independentLineFluxMeasured=False,cases=cases)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(out,f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
