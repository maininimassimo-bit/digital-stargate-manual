from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

PINS={
    "formal": "e16e9ce291c0b0db587ede69abd3f2c4705e2cf4a32e72733ae20acb2e9f5e17",
    "model": "6f5d642bf3b1621cee2d5a35b043cce17795e4feb441788a0bc9d73cc5b4dd2e",
    "observed": "55fcada1f76ac5e2735586d0d667234cf5ec9361af1a0893e5ec99cac32130de",
}
FORMULAS=np.array([[-1.,1.,0.],[-1.,0.,1.],[0.,1.,-1.]])
BASES=((0,1),(0,2),(1,2))
BANDS=("F606W","F658N","F660N")
COUNT=200000
rng=np.random.default_rng(20261209)


def checked(path,key):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"{key} input SHA differs")
    return json.loads(raw)


def rates(observations,key):
    values=[]
    for band in BANDS:
        rows=[row[key] for row in observations if row["band"]==band]
        if len(rows)!=2:
            raise ValueError(f"{band} exposure set differs")
        values.append(sum(rows)/2)
    a=np.asarray(values)
    if not np.all(np.isfinite(a)) or np.any(a<=0):
        raise ValueError("Nonpositive rate")
    return a


def analyze(formal,model,observed):
    if tuple(formal["bands"])!=BANDS:
        raise ValueError("Band order differs")
    mu=rates(observed["perExposure"],"rate")
    sim=rates(model["perExposure"],"rate")
    by_name=("F658N/F606W","F660N/F606W","F658N/F660N")
    np.testing.assert_allclose(np.exp(FORMULAS@np.log(mu)),
                               [formal["ratios"][k]["observed"] for k in by_name],rtol=4e-15)
    np.testing.assert_allclose(np.exp(FORMULAS@np.log(sim)),
                               [formal["ratios"][k]["prediction"] for k in by_name],rtol=4e-15)
    cov=np.array(formal["formalBandCovariance"])
    np.testing.assert_allclose(cov,cov.T,rtol=1e-12,atol=0.)
    sigma=np.linalg.eigvalsh(cov)
    if np.min(sigma)<=0:
        raise ValueError("Nonpositive band covariance")
    flux=rng.multivariate_normal(mu,cov,size=COUNT,check_valid="raise",tol=1e-30)
    if np.any(flux<=0):
        raise ValueError("Nonpositive simulated band rate")
    terms=[]
    for basis in BASES:
        projection=FORMULAS[list(basis)]
        derivative=projection/mu
        transformed=derivative@cov@derivative.T
        residual=projection@np.log(sim/mu)
        distance=float(residual@np.linalg.solve(transformed,residual))
        trial=(np.log(flux)-np.log(mu))@projection.T
        values=np.einsum("ni,ij,nj->n",trial,np.linalg.inv(transformed),trial)
        empirical=float(np.mean(values>=distance))
        analytic=float(np.exp(-.5*distance))
        tolerance=5*np.sqrt(analytic*(1-analytic)/COUNT)+0.001
        if abs(empirical-analytic)>tolerance:
            raise ValueError("Gaussian flux calibration disagrees with delta-method tail")
        terms.append(dict(ratios=[by_name[i] for i in basis],chiSquare=distance,
                          tailProbability=analytic,monteCarloTail=empirical))
    np.testing.assert_allclose([row["chiSquare"] for row in terms],terms[0]["chiSquare"],rtol=1e-12)
    return dict(bases=terms,independentColorDegreesOfFreedom=2)


def main(formal_path,model_path,observed_path,output):
    formal=checked(formal_path,"formal")
    model=checked(model_path,"model")
    observed=checked(observed_path,"observed")
    assert formal["modelReportSha256"]==PINS["model"] and observed["observedGaiaDR4Used"]
    stars={key:analyze(formal["summary"][key],model["summary"][key],observed["summary"][key])
           for key in ("GD71","GD153")}
    result=dict(schema="BKL046_DR4_FORMAL_JOINT_ACS_COLOR_V1",pins=PINS,trialsPerStar=COUNT,seed=20261209,
                totalUncertaintyEstablished=False,modelTreatedAsFixed=True,stars=stars,
                nativeExecutions=0,scientificClosures=0)
    with Path(output).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")

if __name__=="__main__":
    main(*sys.argv[1:])
