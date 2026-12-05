import hashlib
import itertools
import json
from pathlib import Path
import sys

from astropy.io import fits
import numpy as np


def pinned(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError(f"{path.name}: digest mismatch")
    return raw


def vacuum(air):
    vac=air.copy()
    for _ in range(4):
        sigma2=(1e4/vac)**2
        n=1+0.05792105/(238.0185-sigma2)+0.00167917/(57.362-sigma2)
        vac=air*n
    return vac


def detector(grid, throughput, air, profile, shift, slope, scope):
    selected=(air>=scope[0])&(air<=scope[1])&np.isfinite(profile)
    if np.count_nonzero(selected)<20:
        raise ValueError("Insufficient profile support")
    vac=vacuum(air[selected])+shift
    weight=throughput*grid*(grid/4871.37676)**slope
    denominator=np.trapezoid(weight,grid)
    # Merge the native filter and sampled-profile meshes before the short-window integral.
    local_grid=np.unique(np.r_[vac,grid[(grid>vac[0])&(grid<vac[-1])]])
    local_weight=np.interp(local_grid,grid,weight)
    ratio=np.interp(local_grid,vac,profile[selected])
    deficit=np.trapezoid((ratio-1)*local_weight,local_grid)/denominator
    return float(deficit),float(np.trapezoid(local_weight,local_grid)/denominator)


def main():
    directory, muse_path, hst_path, control_path, output=map(Path,sys.argv[1:])
    plan_bytes=(directory/"piano.json").read_bytes()
    plan=json.loads(plan_bytes)
    filter_sha="4d70386091ff85199ac81a2b75f76d59a9093f4fafcb210cb59b6c2b5b385789"
    raw=pinned(directory/"wfc3_uvis2_f487n.fits",filter_sha)
    with fits.open(directory/"wfc3_uvis2_f487n.fits") as f:
        grid=f[1].data["WAVELENGTH"].astype(float)
        curve=f[1].data["THROUGHPUT"].astype(float)
    assert len(raw)==175680 and len(grid)==10456 and np.all(np.diff(grid)>0)
    assert np.all(np.isfinite(curve)) and np.min(curve)>=0 and np.max(curve)<=1
    muse=json.loads(pinned(muse_path,"d43b829331a2895fd759bcf5a00a3b919d785049a4c7b16a4ffc426edcf39f11"))
    hst=json.loads(pinned(hst_path,"9a2622cd9a5e80b1312c5e4d461e3ce2bf165000f4eb6cee86373088fa50424a"))
    controls=json.loads(pinned(control_path,"7380c311a4e4895185656e4bc9d0193016dac36f7ac4a8bdbb0cd9b994c838d9"))
    identity=plan["sourceId"]
    assert controls["target"]["sourceId"]==identity
    scope=plan["observedProfileScopesAirAngstrom"]
    hst_reports={r["sourceId"]:r for r in [controls["target"],*controls["controls"]]}
    hst_radii=dict(plan["aperturePairsForDiagnostic"])
    scenario=[]
    for visit in muse["results"]:
        assert visit["registration"]["accepted"]
        air=np.array(visit["wavelengthAirAngstrom"])
        for sid,source in visit["targets"].items():
            for spec in source.get("apertures",[]):
                if spec["status"]!="MEASURED":
                    continue
                profile=np.array(spec["normalizedProfile"],dtype=float)
                radius=hst_radii[spec["aperturePixel"]]
                obs,=[r for r in hst_reports[sid]["bandContrast"] if r["band"]=="F487N" and r["radiusPixel"]==radius]
                hst_value=obs.get("contrast")
                if sid==identity:
                    direct,=[r for r in hst["contrasts"] if r["band"]=="F487N" and r["radiusPixel"]==radius and
                             r["centerMethod"]=="peak" and r["anchors"]==["F467M","F547M"]]
                    assert abs(hst_value-direct["excessFraction"])<1e-10
                for shift,slope,(name,endpoints) in itertools.product(
                        plan["vacuumOffsetAngstrom"],plan["continuumFLambdaPower"],scope.items()):
                    contrast,coverage=detector(grid,curve,air,profile,shift,slope,endpoints)
                    scenario.append(dict(sourceId=sid,role=visit["role"],museRadiusPixel=spec["aperturePixel"],
                        hstRadiusPixel=radius,museAnnulusPixel=spec["annulusPixel"],profileScope=name,
                        residualVacuumShiftAngstrom=shift,slopeFLambda=slope,projectedContrast=contrast,
                        passbandWeightObserved=coverage,hstContrast=hst_value,
                        hstMinusProjection=None if hst_value is None else hst_value-contrast))
    data=dict(schema="BKL046_MUSE_HST_F487N_PROFILE_PROJECTION_V1",
              planSha256=hashlib.sha256(plan_bytes).hexdigest(),
              systemThroughputSha256=filter_sha,airToVacuumAt4865Angstrom=float(vacuum(np.array([4865.]))[0]),
              fullBandpassCovered=False,stellarAbsorptionIsolated=False,independentSpectrumQualified=False,cases=scenario)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
