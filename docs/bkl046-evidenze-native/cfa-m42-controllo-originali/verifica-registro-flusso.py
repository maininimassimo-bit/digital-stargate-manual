"""Check whether accepted Gaia registration residuals predict held-out flux errors."""
import json
from hashlib import sha256
from math import exp, isfinite, log, sqrt
from pathlib import Path
from statistics import median, mean
import sys

INPUTS = {
    "riscontro-gaia-dr3-avanzato.json": "98b46ea6fd386c24cb28933e5433b0f16989c167185407865b8804e45de052d3",
    "dettaglio-flat-gaia-supporto.json": "98899276a90ba0e90ce4d0dc339facdd4cafa9d77ed709013522992de449b669",
}
VARIANTS = ("dark_only", "flat_a", "flat_b")


def shift(rows, displacement):
    return rows[displacement:] + rows[:displacement]


def contrasts(rows, epoch, reference, normalization):
    relative = [row[epoch] - median(row[u] for u in reference) for row in rows]
    center = median(relative[i] for i in normalization)
    return [value-center for value in relative]


def predict(offset, logflux, normalization, heldout):
    """For each target epoch, fit on other times and hold out sources throughout."""
    times = range(len(offset[0]))
    slopes, base, adjusted, predictor, after = [], [], [], [], []
    for t in times:
        others = [u for u in times if u != t]
        train = []
        for u in others:
            reference = [v for v in others if v != u]
            x = contrasts(offset, u, reference, normalization)
            y = contrasts(logflux, u, reference, normalization)
            train.extend((x[i], y[i]) for i in normalization)
        slope = sum(x*y for x,y in train) / sum(x*x for x,_ in train)
        slopes.append(slope)
        test_x = contrasts(offset, t, others, normalization)
        test_y = contrasts(logflux, t, others, normalization)
        epoch_after = []
        for i in heldout:
            x, y = test_x[i], test_y[i]
            base.append(abs(exp(y)-1)*100)
            val = abs(exp(y-slope*x)-1)*100
            adjusted.append(val)
            epoch_after.append(val)
            predictor.append(abs(x))
        after.append(epoch_after)
    return slopes, base, adjusted, predictor, after



def percentile(values, proportion):
    order = sorted(values)
    position = (len(order)-1)*proportion
    index = int(position)
    if index == len(order)-1:
        return order[index]
    return order[index]+(position-index)*(order[index+1]-order[index])


def ranks(values):
    tagged = sorted((value,index) for index,value in enumerate(values))
    result = [0.0]*len(values)
    first = 0
    while first < len(tagged):
        end = first+1
        while end < len(tagged) and tagged[end][0] == tagged[first][0]:
            end += 1
        for _,index in tagged[first:end]:
            result[index] = (first+end-1)/2
        first = end
    return result


def rho(x, y):
    a, b = ranks(x), ranks(y)
    ma, mb = mean(a), mean(b)
    da, db = [v-ma for v in a], [v-mb for v in b]
    return sum(u*v for u,v in zip(da,db,strict=True)) / sqrt(sum(u*u for u in da)*sum(v*v for v in db))


def main():
    source,out = map(Path,sys.argv[1:])
    loaded = {}
    for filename,pin in INPUTS.items():
        raw=(source/filename).read_bytes()
        if sha256(raw).hexdigest()!=pin:
            raise ValueError(f"Different source {filename}")
        loaded[filename]=json.loads(raw)
    astro, photo = loaded.values()
    sources = photo["sourceIds"]
    frames = photo["frames"]
    table = {frame["name"]:{r["sourceId"]:r["residualSensorPx"] for r in frame["matches"]}
             for frame in astro["results"]}
    if len(set(sources))!=44 or len(set(frames))!=16 or set(table)!=set(frames):
        raise ValueError("Source or exposure census differs")
    offset=[[table[t][star] for t in frames] for star in sources]
    normalize = [i for i,flag in enumerate(photo["trainingMask"]) if flag]
    holdout = [i for i,flag in enumerate(photo["trainingMask"]) if not flag]
    if len(normalize)!=20 or len(holdout)!=24 or not all(isfinite(x) and x>=0 for row in offset for x in row):
        raise ValueError("Invalid held-out partition")
    protocol=Path(__file__).with_name("protocollo.json").read_bytes()
    results=[]
    for j,key in enumerate(VARIANTS):
        flux = [[log(sum(visit[j])) for visit in row] for row in photo["fluxNativeADU"]]
        slopes, base, predicted, dx, epochs = predict(offset,flux,normalize,holdout)
        if len(base)!=384:
            raise ValueError("Incomplete held-out observations")
        changes=[percentile(n,.95)-percentile(base[i*24:(i+1)*24],.95) for i,n in enumerate(epochs)]
        controls=[]
        for step in (1,7,13,19,23,31,37,43):
            _, raw, aligned, randomized, _ = predict(shift(offset,step),flux,normalize,holdout)
            controls.append({"cyclicShift":step,"rho":rho(randomized,raw),
                             "deltaP95PercentPoints":percentile(aligned,.95)-percentile(raw,.95)})
        results.append({"variant":key,"baselineErrorPercent":[percentile(base,p) for p in (.5,.9,.95)],
                        "adjustedErrorPercent":[percentile(predicted,p) for p in (.5,.9,.95)],
                        "spearmanAbsoluteFluxError":rho(dx,base),"slopesLogFluxPerSensorPixel":slopes,
                        "epochP95ImprovedCount":sum(v<0 for v in changes),
                        "epochP95DeltaRangePercentPoints":[min(changes),max(changes)],"controls":controls})
    planted=[[.08*x+(i+1)*.01 for x in row] for i,row in enumerate(offset)]
    planted_slopes, _, planted_residual, _, _ = predict(offset,planted,normalize,holdout)
    if max(abs(x-.08) for x in planted_slopes)>1e-12 or max(planted_residual)>1e-10:
        raise ValueError("Positive control was not recovered")
    result={"schema":"BKL046_M42_REGISTER_FLUX_HELD_OUT_REPLAY_V1","inputs":INPUTS,
            "protocolSha256":sha256(protocol).hexdigest(),"frames":16,
            "normalizationSources":20,"heldoutSources":24,"testPointsPerVariant":384,
            "positiveControlMaxFluxResidualPercent":max(planted_residual),"results":results,
            "independentFields":1,"nativeExecutions":0,"scientificClosures":0}
    with out.open("x",encoding="utf-8",newline="\n") as f:
        print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False),file=f)
    for row in results:
        print(row["variant"],row["baselineErrorPercent"][-1],row["adjustedErrorPercent"][-1],
              row["spearmanAbsoluteFluxError"],row["epochP95ImprovedCount"])


if __name__=="__main__":
    main()
