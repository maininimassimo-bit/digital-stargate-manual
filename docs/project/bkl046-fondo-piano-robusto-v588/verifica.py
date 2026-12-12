"""Compare fixed background estimators on new paired synthetic aperture fields."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

PLAN = "bf8506fe0a22e6e4c514b2678bc606924600a9aa296b3526090d684657d2d70e"


def read(path,pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return json.loads(raw)


def background(np,sky,design,ap_design,tuning,iterations,mad,floor):
    start = sky @ np.linalg.pinv(design).T
    fit = start
    for _ in range(iterations):
        residuals = sky-fit @ design.T
        median = np.median(residuals,axis=1,keepdims=True)
        scale = np.maximum(mad*np.median(np.abs(residuals-median),axis=1,keepdims=True),floor)
        threshold = tuning*scale
        weights = threshold/np.maximum(np.abs(residuals),threshold)
        normal = np.einsum("ni,bn,nj->bij",design,weights,design,optimize=True)
        right = (weights*sky) @ design
        fit = np.linalg.solve(normal,right[:,:,None])[:,:,0]
    return np.column_stack((sky.mean(axis=1),start @ ap_design,fit @ ap_design))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site",type=Path,required=True)
    parser.add_argument("--previous",type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    prev = args.previous or root.parent/"BKL046-conoscenza-fondo-stimato-v587"
    plan = read(root/"protocollo.json",PLAN)
    fixture = read(prev/"292-portable-Protocollo-incertezza-fondo-stimato-apertura-v1.json",plan["fixtureSha256"])
    old = read(prev/"riscontro-v587.json",plan["historicalReplaySha256"])
    if old["distinctRegeneratedFields"]!=24576 or plan["freshSeed"] in (fixture["baseSeed"],641402701):
        raise ValueError("Unexpected baseline or duplicate seed")
    sys.path.insert(0,str(args.site.resolve()))
    import numpy as np
    Path(np.__file__).resolve().relative_to(args.site.resolve())

    y,x = np.indices(fixture["geometry"])
    position = fixture["aperture"]
    ap = ((x>=position["x0"])&(x<position["x0"]+position["width"])
          &(y>=position["y0"])&(y<position["y0"]+position["height"]))
    symmetric = (x>=4)&(x<12)&(y>=4)&(y<12)&~ap
    asymmetric = (x<4)&(y>=6)&(y<10)
    n_ap = int(ap.sum())
    if (n_ap,int(symmetric.sum()),int(asymmetric.sum()))!=(16,48,16):
        raise ValueError("Aperture geometry differs")
    regimens = fixture["regimes"]+plan["extraRegimes"]
    n, count = plan["framesPerDataset"],plan["datasetsPerRegime"]
    truth = fixture["knownTargetFluxElectrons"]
    methods = plan["methods"]
    fields,results = set(),{}
    for i,reg in enumerate(regimens):
        sky = symmetric if reg["sky"]=="symmetric" else asymmetric
        scene = (fixture["backgroundBaseElectrons"]+truth/n_ap*ap
                 +reg.get("gradientElectronsPerPixelX",0)*x+reg.get("gradientElectronsPerPixelY",0)*y)
        if "contaminatedSkyPixels" in reg:
            scene.ravel()[np.flatnonzero(sky)[:reg["contaminatedSkyPixels"]]] += reg["contaminatingSignalElectrons"]
        basis = np.stack((np.ones_like(x),x-x[ap].mean(),y-y[ap].mean()),axis=-1)
        design,ap_design = basis[sky],basis[ap].mean(axis=0)
        if np.linalg.matrix_rank(design)!=3:
            raise ValueError("Sky cannot determine a plane")
        data = np.empty((n*count,*scene.shape))
        for d in range(count):
            for f in range(n):
                seed = np.random.SeedSequence(plan["freshSeed"],spawn_key=(i,d,f))
                rng = np.random.Generator(np.random.PCG64DXSM(seed))
                if "readVariance" in reg:
                    image = rng.poisson(scene).astype(float)+rng.normal(0,np.sqrt(reg["readVariance"]),scene.shape)
                else:
                    image = scene+rng.normal(0,np.sqrt(reg["whiteVariance"]),scene.shape)
                    if "commonModeVariance" in reg:
                        image += rng.normal(0,np.sqrt(reg["commonModeVariance"]))
                fields.add(sha256(image.astype("<f8",copy=False).tobytes()).hexdigest())
                data[d*n+f] = image
        noiseless = scene[None,sky]
        knobs = (plan["huberTuning"],plan["huberIterations"],plan["madConsistencyFactor"],plan["scaleFloorElectrons"])
        noiseless_flux = scene[ap].sum()-n_ap*background(np,noiseless,design,ap_design,*knobs)[0]
        if "expectedFluxOperatorMean" in reg and abs(noiseless_flux[0]-reg["expectedFluxOperatorMean"])>1e-10:
            raise ValueError("Mean background fixture changed")
        estimates = background(np,data[:,sky],design,ap_design,*knobs)
        flux = (data[:,ap].sum(axis=1)[:,None]-n_ap*estimates).reshape(count,n,len(methods))
        values = flux.mean(axis=1)
        margins = plan["studentT7"]*flux.std(axis=1,ddof=1)/np.sqrt(n)
        if not np.isfinite(values).all() or not np.isfinite(margins).all():
            raise ValueError("Nonfinite residuals or intervals")
        regime_result = {}
        for j,name in enumerate(methods):
            error = values[:,j]-truth
            covered = int(np.count_nonzero(np.abs(error)<=margins[:,j]))
            bias = float(error.mean())
            paired = values[:,j]-values[:,0]
            regime_result[name] = {
                "meanBiasElectrons":bias,"biasStandardErrorElectrons":float(error.std(ddof=1)/np.sqrt(count)),
                "truthCoverageCount":covered,"truthCoverageFraction":covered/count,
                "medianIntervalHalfWidthElectrons":float(np.median(margins[:,j])),
                "noiselessFluxElectrons":float(noiseless_flux[j]),
                "pairedMeanChangeVsMeanElectrons":float(paired.mean()),
                "diagnosticCriteriaMet":abs(bias)<=plan["diagnosticBiasLimitElectrons"]
                                        and covered/count>=plan["diagnosticMinimumEmpiricalCoverage"],
            }
        results[reg["id"]] = regime_result
    if len(fields)!=len(regimens)*count*n:
        raise ValueError("Synthetic fields are not unique")
    output = {"schema":plan["schema"],"protocolSha256":PLAN,"datasetsPerRegime":count,
              "freshDistinctSyntheticFields":len(fields),"results":results,
              "passingRegimes":{m:sum(r[m]["diagnosticCriteriaMet"] for r in results.values()) for m in methods},
              "nativeCalls":0,"scientificClosures":0}
    out = (json.dumps(output,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    file = root/"riscontro.json"
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(out)
    if file.read_bytes()!=out:
        raise ValueError("Nonreproducible result")
    print(json.dumps({"sha256":sha256(out).hexdigest(),"fields":len(fields),"passing":output["passingRegimes"],
                      "regimes":{k:{m:[v["meanBiasElectrons"],v["truthCoverageCount"]] for m,v in r.items()}
                                 for k,r in results.items()}}))


if __name__ == "__main__":
    main()
