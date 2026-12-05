"""Compare background algorithms on deterministic Moffat injections in DECam data."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys

PIN = "3bbd722877668f882887b92ccd485d286e5d477d6c0edeabe2dfc3c817fb59bc"
METHODS = ("mean","planeLeastSquares","planeHuber")


def pinned(path,digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site",type=Path,required=True)
    parser.add_argument("--source",type=Path)
    parser.add_argument("--estimator",type=Path)
    parser.add_argument("--integrator",type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    plan = json.loads(pinned(root/"protocollo.json",PIN))
    source = args.source or root.parent/"BKL046-DECam-bordi-holdout-FITS-v519"
    model = args.estimator or root.parent/"BKL046-fondo-piano-robusto-v588"
    integrate = args.integrator or root.parent/"BKL046-Moffat-campo-completo-v585"
    pinned(model/"verifica.py",plan["estimatorSha256"])
    pinned(integrate/"verifica.py",plan["areaIntegratorSha256"])
    estimate = runpy.run_path(str(model/"verifica.py"))["background"]
    area = runpy.run_path(str(integrate/"verifica.py"))["area"]
    knobs = json.loads(pinned(model/"protocollo.json",plan["estimatorKnobsSha256"]))
    receipt = json.loads(pinned(source/"acquisizione.json",plan["acquisitionSha256"]))

    sys.path.insert(0,str(args.site.resolve()))
    import numpy as np
    from astropy.io import fits

    Path(np.__file__).resolve().relative_to(args.site.resolve())
    r = plan["stampHalfSide"]
    y,x = np.mgrid[-r:r+1,-r:r+1]
    core = x*x+y*y <= plan["apertureRadius"]**2
    low,high = plan["skyRadii"]
    annulus = (x*x+y*y>=low**2)&(x*x+y*y<=high**2)
    west = annulus&(x<=plan["asymmetricMaximumX"])
    design = np.stack((np.ones_like(x),x,y),axis=-1)
    target_basis = design[core].mean(axis=0)
    if np.linalg.matrix_rank(design[west])!=3:
        raise ValueError("Asymmetric sky lacks plane rank")
    grid = np.stack((x,y),axis=-1).reshape(-1,2)
    psf = plan["moffat"]
    theta = np.deg2rad(psf["angleDegrees"])
    c,s = np.cos(theta),np.sin(theta)
    q = psf["axisRatio"]
    transform = np.array([[c,s],[-s/q,c/q]])/psf["alpha"]
    nodes,weights = np.polynomial.legendre.leggauss(64)

    def stamp(offset):
        return area(np,grid-offset,transform,psf["beta"],1,(nodes/2,weights/2)).reshape(x.shape)

    phase = np.array(psf["phaseXY"])
    target = stamp(phase)
    neighbor = stamp(phase+plan["neighborOffsetXY"])*plan["neighborToTargetTotalRatio"]
    tflux = float(target[core].sum())
    bleed = float(neighbor[core].sum())/tflux
    settings = tuple(knobs[k] for k in ("huberTuning","huberIterations","madConsistencyFactor","scaleFloorElectrons"))
    (y0,y1),(x0,x1) = plan["regionYX"]
    centers = [(py,px) for py in range(y0+plan["gridStride"]//2,y1,plan["gridStride"])
               for px in range(x0+plan["gridStride"]//2,x1,plan["gridStride"])]
    diag = plan["diagnostics"]
    result = {}
    if len(receipt["visits"])!=6:
        raise ValueError("Visit roster differs")
    for visit,products in sorted(receipt["visits"].items()):
        if products["sci"]["identity"]!=products["dq"]["identity"]:
            raise ValueError("Product identity mismatch")
        arrays = {}
        for role in ("sci","dq"):
            info = products[role]
            name = f"{visit}-{role}.fits"
            if info["file"]!=name:
                raise ValueError("Product filename mismatch")
            raw = pinned(source/name,info["sha256"])
            if len(raw)!=info["bytes"]:
                raise ValueError("Product length differs")
            with fits.open(io.BytesIO(raw),memmap=False) as image:
                hdu = image["S12"]
                if hdu.data.shape!=tuple(plan["shapeYX"]) or (role=="sci" and hdu.header["DETSEC"]!=plan["detsec"]):
                    raise ValueError("Detector geometry differs")
                arrays[role] = hdu.data.copy()

        cutouts, amplitudes = [],[]
        for py,px in centers:
            cut = (slice(py-r,py+r+1),slice(px-r,px+r+1))
            data = arrays["sci"][cut].astype(float)
            mask = arrays["dq"][cut][core|annulus]
            if np.any(mask!=0) or not np.isfinite(data[core|annulus]).all():
                continue
            sky = data[annulus]
            sigma = 1.482602218505602*np.median(np.abs(sky-np.median(sky)))
            if np.isfinite(sigma) and sigma>0:
                cutouts.append(data)
                amplitudes.append(sigma*plan["targetTotalOverLocalMadSigma"])
        if len(cutouts)<100:
            raise ValueError("Too few usable cutouts")
        stack = np.asarray(cutouts)
        amplitude = np.asarray(amplitudes)
        truth = amplitude*tflux
        comparisons = {}
        for scenario in plan["scenarios"]:
            sky = annulus if scenario=="symmetric" else west
            scene = target+neighbor if scenario=="asymmetricWithNeighbor" else target
            injected = stack+amplitude[:,None,None]*scene
            n = int(core.sum())
            basis = design[sky]
            base = stack[:,core].sum(axis=1)[:,None]-n*estimate(np,stack[:,sky],basis,target_basis,*settings)
            measured = injected[:,core].sum(axis=1)[:,None]-n*estimate(np,injected[:,sky],basis,target_basis,*settings)
            relative = measured/truth[:,None]-1
            paired = (measured-base)/truth[:,None]-1
            if not np.isfinite(relative).all() or not np.isfinite(paired).all():
                raise ValueError("Nonfinite recovery measurements")
            comparisons[scenario] = {}
            for j,name in enumerate(METHODS):
                err = relative[:,j]
                med = float(np.median(np.abs(err)))
                within = float(np.mean(np.abs(err)<=diag["pointwiseAbsoluteRelativeLimit"]))
                comparisons[scenario][name] = {
                    "medianSignedRelative":float(np.median(err)),"medianAbsoluteRelative":med,
                    "withinPointwiseLimit":within,
                    "pairedMedianRelative":float(np.median(paired[:,j])),
                    "fullRecoveryDiagnosticMet":med<=diag["medianAbsoluteRelativeLimit"]
                                                and within>=diag["minimumWithinPointwiseLimit"],
                }
        result[visit] = {"acceptedStamps":len(cutouts),"gridStamps":len(centers),"scenarios":comparisons}

    counts = {scenario:{method:sum(r["scenarios"][scenario][method]["fullRecoveryDiagnosticMet"]
                                   for r in result.values()) for method in METHODS} for scenario in plan["scenarios"]}
    report = {"schema":plan["schema"],"protocolSha256":PIN,"visits":result,"passingVisits":counts,
              "acceptedStampsTotal":sum(r["acceptedStamps"] for r in result.values()),
              "targetApertureFraction":tflux,"directNeighborBleedRelativeToTarget":bleed,
              "realBackgrounds":True,"observedSourceTruthAvailable":False,"sourceShotNoiseInjected":False,
              "nativeCalls":0,"scientificClosures":0}
    out = (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    file = root/"riscontro.json"
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(out)
    if file.read_bytes()!=out:
        raise ValueError("Nonreproducible result")
    print(json.dumps({"sha256":sha256(out).hexdigest(),"stamps":report["acceptedStampsTotal"],
                      "passing":counts,"bleed":bleed,
                      "within":[{k:{m:round(row["withinPointwiseLimit"],4) for m,row in v.items()}
                                 for k,v in x["scenarios"].items()} for x in result.values()]}))


if __name__ == "__main__":
    main()
