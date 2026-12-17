"""Compare spatially interleaved and blocked holdouts for M20 zero-plane transfer."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

DRIVER = "95e6341d7c987c78a8a6a1b236aeca457c03039b1ae059da041f25940b281c29"
WIDTH_REPORT = "2770245ec6b408766547de020655a5f32bf354fca37e9cd379766c04d9cb625a"
BLOCKED = "ceac540ecdacff0e264db1cea260bc5d6b41bbaca847ecc1e2837f71fad45072"
HELPER = "c4ebf710cab0f844554600dc64e24ca714b8e666365d2bec4b75c46c97b5789e"
SITE = '    all_pairs = compare(sorted(eligible), {}, ("empirical", "logWidth", "orionFactor"))'
CALL = '    compare_interleaved(np, eligible, stars, reports, old["pairs"], predictions)\n'
METHODS = ("empirical", "logWidth", "orionFactor", "localFactor")


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return value


def main(census, initial, supplements, orion, width, blocked):
    path = width/"larghezza-m20.py"
    source = pinned(path, DRIVER).decode()
    if source.count(SITE) != 1:
        raise ValueError("Unexpected width control site")
    before = json.loads(pinned(width/"riscontro.json", WIDTH_REPORT))
    earlier = json.loads(pinned(blocked/"riscontro.json", BLOCKED))
    helper = orion/"larghezza.py"
    pinned(helper, HELPER)
    factor_grid = runpy.run_path(str(helper))["FACTORS"]
    folds = {}

    def record(np, eligible, stars, reports, pairs, predict):
        for axis, coordinate in (("ra",0),("dec",1)):
            ranked = sorted(eligible, key=lambda identifier: (stars[identifier][coordinate], identifier))
            for idx in (0,1):
                train, held = ranked[idx::2], ranked[1-idx::2]
                if len(train) != len(held) or len(held) != 15 or set(held) & set(train):
                    raise ValueError("Overlapping folds")
                t, h = (np.array([stars[i] for i in ids]) for ids in (train,held))
                center, scale = t.mean(axis=0), t.std(axis=0)
                if (scale<=0).any():
                    raise ValueError("Degenerate training geometry")
                basis = lambda x: np.column_stack((np.ones(len(x)), (x-center)/scale))
                mt,mh = basis(t),basis(h)
                u,s,vh = np.linalg.svd(mt, full_matrices=False)
                if s[-1]/s[0] <= 1e-12:
                    raise ValueError("Singular training geometry")
                inv = (vh.T/s)@u.T
                leverage_t, leverage_h = (((x@inv)**2).sum(axis=1) for x in (mt,mh))
                if abs(leverage_t.sum()-3) > 1e-10:
                    raise ValueError("Invalid training geometry")
                factors = {}
                for ref, visit in reports.items():
                    scores = {k: float(np.median([visit[i]["grid"][k]["relativeLoss"] for i in train]))
                              for k in factor_grid}
                    factors[ref] = min(scores, key=lambda k:(scores[k],abs(1-k)))

                def difference(a,b,subset):
                    aa,bb = (predict(ref,subset,factors[ref]) for ref in (a,b))
                    return {mode: np.array([bb[mode][i]["mag"]-aa[mode][i]["mag"] for i in subset])
                            for mode in METHODS}

                rows = []
                for p in pairs:
                    a,b = p["visits"]
                    train_delta, held_delta = (difference(a,b,subset) for subset in (train,held))
                    scores = {}
                    for mode in METHODS:
                        d = train_delta[mode]
                        scalar = np.abs(held_delta[mode] - np.median(d))
                        affine = np.abs(held_delta[mode] - mh@(inv@d))
                        scores[mode] = {label: dict(median=float(np.median(v)),p90=float(np.quantile(v,.9)))
                                        for label,v in (("scalar",scalar),("affine",affine))}
                    rows.append(dict(pair=[a,b], results=scores))
                folds[f"{axis}-{idx}"] = dict(training=len(train), held=len(held), factors=factors, pairs=rows,
                    maxTrainingLeverage=float(leverage_t.max()), maxHeldLeverage=float(leverage_h.max()),
                    heldStarsAboveTrainingLeverage=int((leverage_h > leverage_t.max()).sum()))

    env = {"__name__": "instrumented", "compare_interleaved": record}
    exec(compile(source.replace(SITE, CALL + SITE), str(path), "exec"), env)
    replayed = env["main"](census, initial, supplements, orion)
    if replayed != before:
        raise ValueError("Frozen width baseline changed")
    rows = [r for f in folds.values() for r in f["pairs"]]
    if len(rows) != earlier["pairFolds"] or len(rows) != 20:
        raise ValueError("Changed evaluation scope")
    totals = {}
    for method in METHODS:
        totals[method] = {}
        for metric in ("median","p90"):
            differences = [r["results"][method]["affine"][metric] - r["results"][method]["scalar"][metric]
                           for r in rows]
            totals[method][metric] = dict(improved=sum(x < -1e-12 for x in differences),
                                          worsened=sum(x > 1e-12 for x in differences))
    return dict(schema="BKL046_ZTF_M20_INTERLEAVED_AFFINE_ZERO_TRANSFER_V1", baselineExactReplay=True,
                trainingOnlyFit=True, interleavedFolds=folds, interleavedSummary=totals, blockedSummary=earlier["summary"],
                pairFolds=len(rows), heldOccurrences=15*len(rows),
                interleavedAboveTrainingLeverage=sum(f["heldStarsAboveTrainingLeverage"]*len(f["pairs"])
                                                     for f in folds.values()),
                blockedAboveTrainingLeverage=earlier["heldStarOccurrencesAboveTrainingLeverage"],
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
