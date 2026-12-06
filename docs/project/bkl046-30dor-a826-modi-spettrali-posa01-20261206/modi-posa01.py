"""Decompose the pinned A826 OH residual covariance and test spatial transfer."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN="587f38a3e3c129fb949e1e5a2b73ca7738fea19522b34052b064dda9efdb2be4"


def analyze(data,np):
    wavelengths=np.asarray(data["airWavelengthsAngstrom"])
    if wavelengths.shape!=(5,) or not np.all(np.diff(wavelengths)>0):
        raise ValueError("Five ordered wavelengths required")
    coordinate=(wavelengths-wavelengths.mean())/(wavelengths[-1]-wavelengths[0])
    basis,_=np.linalg.qr(np.vander(coordinate,5,increasing=True))
    unity=np.ones(5)/np.sqrt(5)
    contrasts={name:np.asarray(weights) for name,weights in data["weights"].items()}
    assert set(contrasts)=={"close","wide"} and all(
        w.shape==(5,) and abs(w@unity)<1e-14 for w in contrasts.values())
    results={}
    for variant in ("raw","linearPlaneRemoved"):
        matrices={}
        leading={}
        stats={}
        for name,source in data["regions"].items():
            matrix=np.asarray(source[variant]["matrix"])
            if matrix.shape!=(5,5) or not np.allclose(matrix,matrix.T,rtol=0,atol=1e-13):
                raise ValueError("Covariance must be symmetric and five-dimensional")
            eigenvalues,vectors=np.linalg.eigh(matrix)
            total=float(np.trace(matrix))
            if total<=0 or eigenvalues[0]<-1e-12*total:
                raise ValueError("Invalid covariance")
            vector=vectors[:,-1]
            vector=vector if vector@unity >= 0 else -vector
            matrices[name]=matrix
            leading[name]=vector
            mode_values=np.diag(basis.T@matrix@basis)
            if not np.isclose(mode_values.sum(),total,rtol=1e-12,atol=0):
                raise ValueError("Orthogonal-mode variances do not reconstruct trace")
            rows={}
            projected=(np.eye(5)-np.outer(unity,unity))
            centered=projected@matrix@projected
            for key,weights in contrasts.items():
                variance=float(weights@matrix@weights)
                expected=source[variant]["contrasts"][key]["full"]
                if not np.isclose(variance,expected,rtol=1e-10,atol=1e-12) or not np.isclose(
                    variance,weights@centered@weights,rtol=1e-10,atol=1e-12):
                    raise ValueError("Contrast is not reproduced after removing uniform mode")
                rows[key]={
                    "observedVariance":variance,
                    "largestCovarianceEigenmodeShareOfContrast":
                        float(eigenvalues[-1]*(weights@vector)**2/variance) if variance>0 else None,
                    "largestEigenmodeFractionOfTotalVarianceRemovedByContrast":
                        float(1-(weights@vector)**2/(weights@weights)),
                }
            stats[name]={"n":source["n"],"uniformModeVarianceFraction":float(unity@matrix@unity/total),
                         "largestEigenvalueFraction":float(eigenvalues[-1]/total),
                         "uniformLargestEigenvectorCosine":float(unity@vector),
                         "degree0To4VarianceFractions":(mode_values/total).tolist(),
                         "contrast":rows}
        for v_name,s in stats.items():
            validation=matrices[v_name]
            s["acrossRegions"]={t_name:{
                "largestModeFractionWhenAppliedToValidationRegion":
                    float(v@validation@v/np.trace(validation)),
                "absoluteLargestModeCosineWithValidationRegion":float(abs(v@leading[v_name])),
            } for t_name,v in leading.items() if t_name!=v_name}
        results[variant]=stats
    return results


def main():
    source,runtime,destination=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    raw=source.read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Covariance report does not match the replicated result")
    data=json.loads(raw)
    result={"scope":"five OH channels in two reductions of the same single exposure",
            "sourceCovarianceSha256":PIN,"regions":analyze(data,np),
            "independentPhysicalExposure":False,"scientificEquivalenceVerified":False}
    with destination.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
