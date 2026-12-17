"""Compare pixfrac on the intersection of both exposure-pair supports."""
from hashlib import sha256
import itertools
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

previous, baseline, plan, runtime, engine, archive, output = map(Path,sys.argv[1:])
pins = {
    "misura.py": "2a7ba61afd147680de5fa279e8913d45914510f6fde8d3b95de62d0fab61ca9b",
    "riscontro.json": "0afc0e2ecad48a2d6d843ba3c5e61644f33d56d572cd803b331088bac78f38d2",
}


def pinned(name):
    value=(previous/name).read_bytes()
    if sha256(value).hexdigest()!=pins[name]:
        raise ValueError(f"Pin differs: {name}")
    return value


prior=pinned("riscontro.json")
source=pinned("misura.py").decode()
needle='        pair=[frame["meta"]["name"] for frame in frames]'
if source.count(needle)!=1:
    raise ValueError("Frozen instrumentation point differs")
hook='\n        collect(np, source_id, band, visit, pair, scale, pixfrac, common, a-b, design)'
matches={}
comparisons=[]


def collect(np, source_id, band, visit, pair, scale, pixfrac, common, difference, design):
    key=(source_id, band, visit, scale)
    if pixfrac==.7:
        if key in matches:
            raise ValueError("Repeated first branch")
        matches[key]=(pair,common,difference)
        return
    if pixfrac!=1.:
        raise ValueError("Unfrozen pixfrac")
    previous_pair,first_valid,first=matches.pop(key)
    if pair!=previous_pair:
        raise ValueError("Exposure pair changed")
    use=common&first_valid
    shared=int(use.sum())
    if shared<40:
        raise ValueError("Incomplete common annulus")
    xy=design[use]
    if np.linalg.matrix_rank(xy)!=3:
        raise ValueError("Plane fit lacks full rank")
    def detrend(values):
        coefficients=np.linalg.lstsq(xy,values[use],rcond=None)[0]
        return values-design@coefficients
    r0,r1=(detrend(values) for values in (first,difference))
    lags={}
    for lag in (.05,.10):
        stride=round(lag/scale)
        x=(np.s_[:,:-stride],np.s_[:,stride:])
        y=(np.s_[:-stride,:],np.s_[stride:,:])
        for axis,(left,right) in (("x",x),("y",y)):
            kept=use[left]&use[right]
            count=int(kept.sum())
            if count<40:
                raise ValueError("Incomplete common pair support")
            def endpoints(values):
                a,b=(values[s][kept] for s in (left,right))
                corr=float(np.corrcoef(a,b)[0,1])
                covariance=float(np.cov(a,b,ddof=1)[0,1])
                semi=float(np.mean((a-b)**2)/2)
                if not all(np.isfinite(value) for value in (corr,covariance,semi)):
                    raise ValueError("Undefined endpoint")
                return dict(pearson=corr,covariance=covariance,semivariance=semi)
            low,high=map(endpoints,(r0,r1))
            lags[f"{lag}/{axis}"]=dict(count=count,low=low,high=high,
                    pearsonDelta=high["pearson"]-low["pearson"],
                    semivarianceDelta=high["semivariance"]-low["semivariance"])
    comparisons.append(dict(source=source_id,filter=band,visit=visit,pair=pair,scaleArcsec=scale,
                            supportBefore=[int(first_valid.sum()),int(common.sum())],
                            sharedPixels=shared,sharedSupportSha256=sha256(np.packbits(use).tobytes()).hexdigest(),
                            lags=lags))


original=sys.argv
with TemporaryDirectory(dir=output.parent) as temp:
    replay=Path(temp)/"replay.json"
    try:
        sys.argv=[str(previous/"misura.py"),*(str(value) for value in (baseline,plan,runtime,engine,archive,replay))]
        exec(compile(source.replace(needle,needle+hook),str(previous/"misura.py"),"exec"),
             {"__file__":str(previous/"misura.py"),"collect":collect})
    finally:
        sys.argv=original
    if replay.read_bytes()!=prior:
        raise ValueError("Prior N11B result failed exact replay")

if matches or len(comparisons)!=24 or len({tuple(row["pair"]) for row in comparisons})!=4:
    raise ValueError("Frozen paired roster differs")
summary={}
for scale,lag,axis in itertools.product((.025,.05),(.05,.10),("x","y")):
    kept=[row["lags"][f"{lag}/{axis}"] for row in comparisons if row["scaleArcsec"]==scale]
    ds=[entry["pearsonDelta"] for entry in kept]
    semi=[entry["semivarianceDelta"] for entry in kept]
    summary[f"{scale}/{lag}/{axis}"]=dict(n=len(ds),correlationIncreased=sum(x>0 for x in ds),
                    medianPearsonDelta=median(ds),pearsonDeltaRange=[min(ds),max(ds)],
                    semivarianceIncreased=sum(x>0 for x in semi),medianSemivarianceDelta=median(semi))

report=dict(schema="BKL046_N11B_DRIZZLE_PIXFRAC_FIXED_SUPPORT_V1",pins=pins,priorByteReproduced=True,
            uniqueExposurePairs=4, rows=comparisons, summary=summary,detectorNoiseIsolated=False,
            nativeExecutions=0, scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")