"""Propagate measured stellar scale variation to the real SMP31 saturation recovery."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from statistics import median
import sys

ROOT=Path(__file__).parent.parent
RECOVER=ROOT/"BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206/riscontro.json"
RECOVER_SHA="d3770944b4311f9144d6de31fbc603e53f7bfb417aadad129ee73ea9a724c1a7"
STELLAR=ROOT/"BKL046-DeMCELS-SMP31-scala-allineamento-stelle-20261206/riscontro.json"
STELLAR_SHA="3fdf59d0a330855d8f0c3b8041788c74f0e879a7c81237d5e99e011b1b65617f"


def load(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"{path.name}: fingerprint differs")
    return json.loads(content)


def quantify(v):
    assert v
    return {"count":len(v),"fractionalDifferenceMin":min(v),"fractionalDifferenceMedian":median(v),
            "fractionalDifferenceMax":max(v),"withinFivePercent":sum(abs(x)<=.05 for x in v)}


def response(case,short_offsets,proxy_offsets):
    combined,measured=case["filled"],case["measuredPixelsOnly"]
    if "failure" in combined or "failure" in measured:
        raise ValueError("Missing linked aperture measurement")
    nominal=combined["fractionalDifference"]
    assert measured["independentUnflaggedProxyPerSecond"]==combined["independentUnflaggedProxyPerSecond"]
    ref=combined["independentUnflaggedProxyPerSecond"]
    observed=measured["recoveredPerSecond"]
    fill=combined["recoveredPerSecond"]-observed
    if not (fill>0 and ref>0 and all(1+x>0 for x in [*short_offsets.values(),*proxy_offsets.values()])):
        raise ValueError("Invalid measured flux or held stellar scale ratio")

    def adjusted(ds,dp):
        return (observed+fill*(1+ds))/(ref*(1+dp))-1

    assert abs(adjusted(0,0)-nominal)<1e-14
    paired={star:adjusted(short_offsets[star],proxy_offsets[star])
            for star in sorted(short_offsets.keys()&proxy_offsets.keys())}
    return {"radiusArcsec":case["radiusArcsec"],"nominalFractionalDifference":nominal,
            "filledComponentFractionOfIntegratedFlux":fill/combined["recoveredPerSecond"],
            "sameHeldStarBothScales":quantify(list(paired.values())),
            "sameHeldStarCases":paired,
            "shortScaleOnly":quantify([adjusted(ds,0) for ds in short_offsets.values()]),
            "proxyScaleOnly":quantify([adjusted(0,dp) for dp in proxy_offsets.values()]),
            "crossProductScaleStress":quantify([adjusted(ds,dp)
                                               for ds,dp in product(short_offsets.values(),proxy_offsets.values())])}


def run():
    recovered=load(RECOVER,RECOVER_SHA)
    prior=load(STELLAR,STELLAR_SHA)
    calibration={(r["long"],r["short"]):r["stellarCalibration"]["photometry"][0] for r in prior["cases"]}
    proxy={r["long"]:r for r in recovered["proxyCalibrations"]}
    assert len(calibration)==17 and len(proxy)==8
    cases=[]
    for case in recovered["cases"]:
        key=(case["long"],case["independent30SecondTemplate"])
        prev=calibration[key]
        assert prev["radiusArcsec"]==2.5
        a=prev["holdoutFractionalResiduals"]
        b=proxy[key[0]]["heldStellarScaleResidual"]
        cases.append({"long":key[0],"template":key[1],"shortHeldStars":len(a),"proxyHeldStars":len(b),
                      "radii":[response(m,a,b) for m in case["radii"]]})
    by_radius={}
    for radius in (1.5,2.5,3.5):
        rows=[a for r in cases for a in r["radii"] if a["radiusArcsec"]==radius]
        by_radius[str(radius)]={
            "nominalWithinFivePercent":sum(abs(a["nominalFractionalDifference"])<=.05 for a in rows),
            "allSameHeldStarSensitivityCasesWithinFivePercent":sum(
                a["sameHeldStarBothScales"]["withinFivePercent"]==a["sameHeldStarBothScales"]["count"] for a in rows),
            "someSameHeldStarSensitivityCasesWithinFivePercent":sum(a["sameHeldStarBothScales"]["withinFivePercent"]>0 for a in rows),
            "allCrossProductSensitivityCasesWithinFivePercent":sum(
                a["crossProductScaleStress"]["withinFivePercent"]==a["crossProductScaleStress"]["count"] for a in rows),
            "sameHeldStarMinimumCount":min(a["sameHeldStarBothScales"]["count"] for a in rows),
            "sameHeldStarMaximumCount":max(a["sameHeldStarBothScales"]["count"] for a in rows),
        }
    return {"schema":"BKL046_SMP31_REAL_SATURATION_SCALE_SENSITIVITY_V1",
            "recoveredProductSha256":RECOVER_SHA,"stellarScopeSha256":STELLAR_SHA,
            "sameHeldStarScaleStressPreservesMatchedIdentity":True,
            "geometryAndPSFFixed":True,"nebulaUsedToFitScale":False,
            "individualStarScalesUsedOnlyAsStress":True,"intervalsAreNotConfidenceIntervals":True,
            "absoluteLinearityQualified":False,"scientificClosure":False,"byRadius":by_radius,"cases":cases}


if __name__=="__main__":
    with Path(sys.argv[1]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(run(),out,indent=2,allow_nan=False)
        out.write("\n")
