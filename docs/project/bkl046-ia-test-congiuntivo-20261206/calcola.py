"""Compare the all-or-none IA claim with simultaneous endpoint reporting."""
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from scipy.stats import binom

ENGINE="2ac94db14bd7da76169d2bbc25195abf381586fb4fa822620052ea04b9b7a03b"
PRIOR="c6958ea6d8a1f50e65d926c4f6c99c4c72d2a71ac5f7a01af82c9b232d77a57f"
MODELS={
    "globalAllMustPass":F(1,20),
    "simultaneousEndpointBounds":F(1,1400),
}
TARGETS={"independentEndpoints":.8**(1/70),"uncertainEndpointDependence":float(F(349,350))}


def verified(path,digest):
    assert sha256(path.read_bytes()).hexdigest()==digest,path
    return path


def calculate(previous,output):
    engine=runpy.run_path(str(verified(previous/"calcola.py",ENGINE)))
    exact=engine["cdf_exact"]
    prior=json.loads(verified(previous/"riscontro.json",PRIOR).read_bytes())
    assert prior["illustrativeEndpoints"]==70 and prior["confirmedIndependentUnits"]==0
    all_models={}
    for mode,alpha in MODELS.items():
        calibrated=dict(engine["n_for_cap"].__globals__,ALPHA=alpha)
        # Reuse the pinned quota calculation with just the alpha allocation changed.
        import types
        n_for_cap=types.FunctionType(engine["n_for_cap"].__code__,calibrated)
        output_rows=[]
        for old in prior["designs"]:
            probability=F(old["trueRiskScenario"])
            by_assumption={}
            for name,threshold in TARGETS.items():
                for allowed in range(300):
                    n=n_for_cap(allowed)
                    if binom.cdf(allowed,n,float(probability))<threshold:
                        continue
                    marginal=exact(n,allowed,probability)
                    null=exact(n,allowed,F(1,100))
                    previous_n=exact(n-1,allowed,F(1,100))
                    assert null<=alpha<previous_n
                    if name=="independentEndpoints":
                        assert marginal**70>=F(4,5)
                        family_power=float(marginal)**70
                    else:
                        assert marginal>=F(349,350)
                        family_power=float(1-70*(1-marginal))
                    by_assumption[name]=dict(unitsPerEndpoint=n,allowedEvents=allowed,
                                             familyPowerOrLowerBound=family_power)
                    break
                else:
                    raise RuntimeError(f"No candidate: {mode} {probability} {name}")
            if mode=="simultaneousEndpointBounds":
                for name,legacy in (("independentEndpoints","independentEndpoints"),
                                    ("uncertainEndpointDependence","arbitraryDependenceUnionBound")):
                    assert by_assumption[name]["unitsPerEndpoint"]==old["designs"][legacy]["unitsPerEndpoint"]
            output_rows.append(dict(trueRiskScenario=str(probability),powerAssumptions=by_assumption))
        all_models[mode]=dict(perEndpointNullLevel=str(alpha),rows=output_rows)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL046_IA_ALL_OR_NONE_VS_SIMULTANEOUS_ILLUSTRATIVE_V1",
                   "priorFamilyStudySha256":PRIOR,"workingPopulationSizePerEndpointUnknown":True,
                   "illustrativeEndpoints":70,"hypothesisRejectsOnlyWhenAllComponentsReject":True,
                   "separateEndpointClaimsAuthorized":False,"ownerCriteriaChanged":False,"models":all_models,
                   "confirmedIndependentUnits":0},f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    calculate(*map(Path,sys.argv[1:]))
