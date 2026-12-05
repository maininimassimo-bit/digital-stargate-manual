"""Check both-profile coverage and interval-score sensitivity on the same Gaia IDs."""
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).parent.parent
PRIOR = ROOT / "BKL046-F656N-NGC6440-intervalli-distinti-UVIS1-20261205"
SOURCE = "83df496c400e2669bc5a2a57e865a802e29dd962c38477a8ed89db064c0a5fc8"
BASELINE = "589b97911c804b83e95fb3900d5d5e9d574bdbbb049cbe941f355c63878588c9"


def pinned(path,wanted):
    content = path.read_bytes()
    if sha256(content).hexdigest() != wanted:
        raise ValueError(f"Pin differs: {path.name}")
    return content


def per_source(test, settings):
    result = {}
    for sid, (residual, sigma) in test.items():
        widths = {"nominal":1.96*sigma, "scalar":settings["scalar"]*sigma,
                  "floor":1.96*math.hypot(sigma,settings["floor"])}
        result[sid] = {name:(abs(residual)<=w, 2*w+40*max(0,abs(residual)-w))
                       for name,w in widths.items()}
    return result


def summarize(models):
    gauss, moffat = (models[m] for m in ("gauss","moffat"))
    paired = sorted(gauss.keys() & moffat.keys())
    if not paired:
        raise ValueError("No common held Gaia IDs")
    result = {}
    for name in ("nominal","scalar","floor"):
        g = [gauss[s][name] for s in paired]
        m = [moffat[s][name] for s in paired]
        score_delta = [0.5*(gauss[s][name][1]-gauss[s]["nominal"][1]
                            +moffat[s][name][1]-moffat[s]["nominal"][1]) for s in paired]
        omitted = [mean(score_delta[:i]+score_delta[i+1:]) for i in range(len(paired))]
        result[name] = dict(coveredBoth=sum(x[0] and y[0] for x,y in zip(g,m,strict=True)),
                            coveredOnlyGauss=sum(x[0] and not y[0] for x,y in zip(g,m,strict=True)),
                            coveredOnlyMoffat=sum(y[0] and not x[0] for x,y in zip(g,m,strict=True)),
                            coveredNeither=sum(not x[0] and not y[0] for x,y in zip(g,m,strict=True)),
                            sourcesWithLowerMeanScoreVsNominal=sum(x<0 for x in score_delta),
                            meanScoreDifferenceVsNominal=mean(score_delta),
                            scoreDifferenceOmitOneRange=[min(omitted),max(omitted)])
    return dict(commonSources=len(paired),sourcesOnlyGauss=len(gauss.keys()-moffat.keys()),
                sourcesOnlyMoffat=len(moffat.keys()-gauss.keys()),intervals=result)


def main():
    runtime,scipy,output=map(Path,sys.argv[1:])
    source=PRIOR/"verifica.py"
    text=pinned(source,SOURCE).decode()
    expected=json.loads(pinned(PRIOR/"riscontro.json",BASELINE))
    anchor='    scored[model]={"calibration":settings,"test":result,"calibrationRows":sum(map(len,training))}'
    if text.count(anchor)!=1:
        raise ValueError("Frozen instrumentation anchor differs")
    text=text.replace(anchor,anchor+"\n    models[model]=per_source(test,settings)")
    end=text.rindex('with destination.open("x"')
    models={}
    env={"__name__":"ngc6440_paired_coverage_audit","__file__":str(source),"models":models,"per_source":per_source}
    old=sys.argv
    try:
        sys.argv=[str(source),str(ROOT),str(PRIOR),str(runtime),str(scipy),str(output)]
        exec(compile(text[:end],str(source),"exec"),env)
    finally:
        sys.argv=old
    if json.loads(json.dumps(env["report"]))!=expected:
        raise ValueError("Frozen pilot was not reproduced")
    report=dict(schema="BKL046_NGC6440_PAIRED_PROFILE_COVERAGE_V1",baselineSha256=BASELINE,
                originalPilotReproduced=True,results=summarize(models),heldVisitPairs=1,
                independentConfirmation=False,scientificClosures=0,pixInsightStarted=False)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
