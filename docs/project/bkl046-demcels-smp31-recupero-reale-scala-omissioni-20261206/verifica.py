"""Refit the SMP31 masked-core transfer scales after removing each calibration star."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

ROOT=Path(__file__).parent.parent
RECOVER=ROOT/"BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
RECOVER_CODE_SHA="619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c"
RECOVER_REPORT_SHA="d3770944b4311f9144d6de31fbc603e53f7bfb417aadad129ee73ea9a724c1a7"
STELLAR=ROOT/"BKL046-DeMCELS-SMP31-scala-allineamento-stelle-20261206/riscontro.json"
STELLAR_SHA="3fdf59d0a330855d8f0c3b8041788c74f0e879a7c81237d5e99e011b1b65617f"


def pinned(path,want):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=want:
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw


def recover_methods():
    file=RECOVER/"verifica.py"
    scope={"__name__":"fixed_source","__file__":str(file)}
    exec(compile(pinned(file,RECOVER_CODE_SHA),str(file),"exec"),scope)
    return scope


def actual_calibrations(prior,methods):
    read,program=(methods[k] for k in ("read","program"))
    photo,psf,align,cal_code=(program(k) for k in ("photometry","psf","align","calibrationCode"))
    selection=cal_code["candidates"](read("catalog")[1])
    cal=json.loads(read("calibration")[1])
    train,held=set(cal["trainingSourceIds"]),set(cal["holdoutSourceIds"])
    assert {name for name,_ in selection}==train|held
    records={r["observation"]:r for r in json.loads(read("detectors")[1])["observations"]}

    def stars(name):
        frame=photo["prepare"](methods["DETECTORS"],records[name])
        return align["stars_measure"](frame,selection,photo,psf)

    source=stars(prior["proxy"])
    scales={}
    for entry in prior["proxyCalibrations"]:
        key=entry["long"]
        result=align["estimate"](source,stars(key),train,held)["photometry"][0]
        if (result["radiusArcsec"]!=2.5 or result["scale"]!=entry["scale590ToLong"]
                or result["holdoutFractionalResiduals"]!=entry["heldStellarScaleResidual"]):
            raise ValueError("Measured reference calibration differs from archived result")
        assert set(result["training"]).isdisjoint(held)
        scales[key]=result
    return scales


def without(fit,name):
    retained=[value for star,value in fit["training"].items() if star!=name]
    if len(retained)<3:
        return None
    scale=median(retained)
    assert min(fit["scale"],scale)>0
    return scale/fit["scale"]


def sensitivity(case,omissions):
    reference=case["filled"]["independentUnflaggedProxyPerSecond"]
    visible=case["measuredPixelsOnly"]["recoveredPerSecond"]
    fill=case["filled"]["recoveredPerSecond"]-visible
    nominal=case["filled"]["fractionalDifference"]
    assert abs((visible+fill)/reference-1-nominal)<1e-14
    ratios={name:(visible+fs*fill)/(ps*reference)-1 for name,(fs,ps) in omissions.items()}
    return {"radiusArcsec":case["radiusArcsec"],"nominalFractionalDifference":nominal,
            "count":len(ratios),"range":[min(ratios.values()),max(ratios.values())] if ratios else None,
            "withinFivePercent":sum(abs(x)<=.05 for x in ratios.values()),"leaveOneStar":ratios}


def run():
    prior=json.loads(pinned(RECOVER/"riscontro.json",RECOVER_REPORT_SHA))
    stellar=json.loads(pinned(STELLAR,STELLAR_SHA))
    methods=recover_methods()
    proxies=actual_calibrations(prior,methods)
    templates={(r["long"],r["short"]):r["stellarCalibration"]["photometry"][0] for r in stellar["cases"]}
    cases=[]
    for case in prior["cases"]:
        key=(case["long"],case["independent30SecondTemplate"])
        p=proxies[key[0]]
        s=templates[key]
        assert s["radiusArcsec"]==p["radiusArcsec"]==2.5
        assert median(s["training"].values())==s["scale"]
        choices={}
        excluded=[]
        for name in sorted(p["training"].keys()|s["training"].keys()):
            fs,ps=without(s,name),without(p,name)
            if fs is None or ps is None:
                excluded.append(name)
            else:
                choices[name]=(fs,ps)
        cases.append({"long":key[0],"template":key[1],
                      "shortTrainingStars":len(s["training"]),"proxyTrainingStars":len(p["training"]),
                      "trainingStarsCommon":len(s["training"].keys()&p["training"].keys()),
                      "refitsExcludedBelowThreeStars":excluded,
                      "radii":[sensitivity(m,choices) for m in case["radii"]]})
    assert len(cases)==17 and len(proxies)==8
    summary={}
    for radius in (1.5,2.5,3.5):
        rows=[r for case in cases for r in case["radii"] if r["radiusArcsec"]==radius]
        audited=[a for a in rows if a["count"]>0]
        summary[str(radius)]={
            "nominalWithinFivePercent":sum(abs(a["nominalFractionalDifference"])<=.05 for a in rows),
            "casesWithEligibleOmissions":len(audited),
            "casesWithoutEligibleOmissions":len(rows)-len(audited),
            "withinFivePercentForAllEligibleOmissions":sum(a["count"]==a["withinFivePercent"] for a in audited),
            "outsideFivePercentForAllEligibleOmissions":sum(a["withinFivePercent"]==0 for a in audited),
            "maximumChangeFromNominalPercentagePoints":100*max(
                abs(x-a["nominalFractionalDifference"]) for a in audited for x in a["range"]),
        }
    return {"schema":"BKL046_SMP31_REAL_SATURATION_SCALE_REFIT_V1","sourceRecoverySha256":RECOVER_REPORT_SHA,
            "sourceScaleArchiveSha256":STELLAR_SHA,"allEightProxyFitsReproducedOnActualFITS":True,
            "sameIdentityOmittedFromBothScales":True,"supportAndPSFFixed":True,
            "photometricLinearityQualified":False,"scientificClosure":False,"byRadius":summary,"cases":cases}


if __name__=="__main__":
    with Path(sys.argv[1]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(run(),out,indent=2,allow_nan=False)
        out.write("\n")
