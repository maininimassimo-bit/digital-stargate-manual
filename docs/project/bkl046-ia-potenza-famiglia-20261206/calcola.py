"""Calculate family-level planning power for the prior illustrative IA design."""
from fractions import Fraction as F
from hashlib import sha256
import json
from math import comb
from pathlib import Path
import sys
from zipfile import ZipFile

from scipy.stats import binom

PIN="80aa5019d8791981b073721fb4fa06062dfcfec63f077e16b4353fd739191885"
K=70
ALPHA=F(1,1400)
UNION_TARGET=F(349,350)


def n_for_cap(k):
    lo,hi=k,max(2000,k*500)
    while binom.cdf(k,hi,.01)>float(ALPHA):
        hi*=2
    while lo+1<hi:
        mid=(lo+hi)//2
        if binom.cdf(k,mid,.01)<=float(ALPHA):
            hi=mid
        else:
            lo=mid
    return hi


def cdf_exact(n,k,p):
    a,b=p.numerator,p.denominator
    q=b-a
    return F(sum(comb(n,j)*a**j*q**(n-j) for j in range(k+1)),b**n)


def main(root,output):
    older=root/"DSG-Shared-BKL046-IA-potenza-campione-fisso-80aa5019d879"/"BKL046-IA-potenza-campione-fisso-v1.zip"
    assert sha256(older.read_bytes()).hexdigest()==PIN
    with ZipFile(older) as archive:
        plan=json.loads(archive.read("protocollo.json"))
    assert plan["historicalQuotas"]==[n_for_cap(k) for k in range(3)]
    assert F(plan["pLimit"])==F(1,100) and F(plan["alpha"])/K==ALPHA
    results=[]
    for declared in plan["alternatives"]:
        p=F(declared)
        scenarios={}
        objectives=(("perEndpoint",.8),("independentEndpoints",.8**(1/K)),("arbitraryDependenceUnionBound",float(UNION_TARGET)))
        for objective,threshold in objectives:
            for k in range(300):
                n=n_for_cap(k)
                power=binom.cdf(k,n,float(p))
                if power<threshold:
                    continue
                exact=cdf_exact(n,k,p)
                assert cdf_exact(n,k,F(1,100))<=ALPHA<cdf_exact(n-1,k,F(1,100))
                if objective=="independentEndpoints":
                    assert exact**K>=F(4,5)
                else:
                    assert exact>=(UNION_TARGET if objective=="arbitraryDependenceUnionBound" else F(4,5))
                scenarios[objective]=dict(
                    unitsPerEndpoint=n,maxAllowedEvents=k,perEndpointPower=float(exact),
                    jointIfIndependent=float(exact)**K,
                    jointUnionBound=max(0.0,1-K*(1-float(exact))),
                )
                break
            else:
                raise RuntimeError(f"No candidate within search cap: {declared} {objective}")
        results.append(dict(trueRiskScenario=declared,designs=scenarios))
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL046_IA_FAMILY_POWER_ILLUSTRATIVE_V1","sourceStudySha256":PIN,
                   "illustrativeEndpoints":K,"riskLimit":"1/100","perEndpointAlpha":str(ALPHA),
                   "familyPowerTarget":"4/5","perEndpointPowerTargetForUnionBound":str(UNION_TARGET),
                   "designs":results,"confirmedIndependentUnits":0,"ownerCriteriaChanged":False},
                  f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
