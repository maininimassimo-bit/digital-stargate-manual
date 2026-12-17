from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median
import sys

DETAIL_SHA = "e22f7e205b93737077ae4947bf13ef7bf8688a98616cd4b5ccbc4d056e7f4266"
PROTOCOL_SHA = "513d6cdeea4706466417434691883d5b8bc978fac5c5aca926db8ab57be2635f"
SIZES = (1, 3, 7)
BAND = 512
MIN_TRAIN = 8
MODES = (
    ("within_epoch_ccd", True, True),
    ("within_epoch_pooled", True, False),
    ("other_epoch_ccd", False, True),
    ("other_epoch_pooled", False, False),
)


def read(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Input differs: {path}")
    return json.loads(raw)


def seal(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as handle:
            handle.write(raw)


def baseline(v):
    return (v["varA"]+v["varB"])/2


def models(values):
    marginal = median(baseline(v) for v in values)
    fraction = median(v["cross"]/baseline(v) for v in values)
    if marginal <= 0 or not -1 < fraction < 1:
        raise ValueError("Degenerate training variance")
    return dict(zero_cross=marginal, normalized_cross=marginal*(1-fraction),
                direct_difference=median(v["difference"] for v in values))


def evaluate(rows):
    result = {}
    for name in rows[0]["prediction"]:
        ratios = [r["prediction"][name]/r["truth"] for r in rows]
        errors = [abs(ratio-1) for ratio in ratios]
        result[name] = dict(medianAbsoluteRelativeError=median(errors), medianRatio=median(ratios),
                            withinFactorTwo=sum(.5 <= q <= 2 for q in ratios))
    return result


def main(source, out):
    observations = read(source/"riscontro.json", DETAIL_SHA)
    reference = read(source/"protocollo-finale.json", PROTOCOL_SHA)
    if reference["axis"] != "NOISE_FLUX/3" or [p["runs"] for p in observations] != reference["runs"]:
        raise ValueError("Axis or run identity differs")
    seal(out/"protocollo-finale.json", dict(
        schema="BKL046_IC1805_PAIRED_BACKGROUND_TRAINING_ONLY_V1", axis="NOISE_FLUX/3",
        upstream=dict(detailSHA256=DETAIL_SHA, protocolSHA256=PROTOCOL_SHA),
        bandPixels=BAND, excludedAdjacentBands=1, minTrainingTiles=MIN_TRAIN,
        trainingModes=[m[0] for m in MODES], apertures=SIZES,
        models=dict(zero_cross="training median of mean marginal variances",
                    normalized_cross="zero_cross times one minus median normalized covariance",
                    direct_difference="training median of observed difference variance"),
        scoring=["median absolute relative error", "median prediction/truth", "count within factor two"],
        scope="other epoch still observes the same field; the guard is in reference detector y coordinates"))
    groups = defaultdict(list)
    for p in observations:
        run = p["runs"][0]
        for tile in p["tiles"]:
            x, y = tile["center"]
            groups[(run,tile["ccd"],y//BAND)].append(tile)
            for v in tile["apertures"].values():
                if min(v["varA"], v["varB"], v["difference"]) <= 0 or not math.isclose(
                    v["difference"], baseline(v)-v["cross"], rel_tol=1e-11
                ):
                    raise ValueError("Inconsistent variance on input")
    scored, coverage = defaultdict(list), defaultdict(lambda: [0,0])
    for (run, ccd, band), heldout in sorted(groups.items()):
        for mode, same_epoch, same_ccd in MODES:
            training = [(key, members) for key, members in groups.items()
                        if (key[0]==run)==same_epoch and (key[1]==ccd or not same_ccd)
                        and abs(key[2]-band)>1]
            train_size = sum(len(members) for _,members in training)
            count = coverage[(run,mode)]
            count[0] += len(heldout)
            if train_size < MIN_TRAIN:
                continue
            count[1] += len(heldout)
            for side in SIZES:
                key = str(side)
                prediction = models([t["apertures"][key] for _,members in training for t in members])
                for t in heldout:
                    scored[(run,mode,side)].append(dict(ccd=ccd, band=band, center=t["center"],
                        trainingTiles=train_size, trainingGroups=[k for k,_ in sorted(training)],
                        prediction=prediction, truth=t["apertures"][key]["difference"]))
    summary = []
    details = []
    for (run,mode), (eligible,available) in sorted(coverage.items()):
        for side in SIZES:
            rows = scored[(run,mode,side)]
            if len(rows) != available:
                raise ValueError("Coverage mismatch")
            summary.append(dict(run=run, mode=mode, side=side, eligible=eligible,
                                evaluated=available, scores=evaluate(rows) if rows else {}))
            details.append(dict(run=run, mode=mode, side=side, tiles=rows))
    seal(out/"riepilogo.json", dict(rows=summary, scientificClosure=False))
    seal(out/"riscontro.json", details)


if __name__ == "__main__":
    main(*(Path(p) for p in sys.argv[1:]))
