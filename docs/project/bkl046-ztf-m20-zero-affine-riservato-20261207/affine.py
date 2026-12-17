"""Compare spatially affine and constant training-only zero corrections on M20."""
from hashlib import sha256
import json
from pathlib import Path
import sys

CODE = "08afcf41ce4fe1a62858603a29f0ae1926da58d96bb223dad97da5e4e40b016a"
REPORT = "22492435eebc4be43148e21ba13ce6260444456bec5c9c72c4cb0520f6a81d2a"
CALL = 'collect_zero(np, f"{axis}-{name}", old["pairs"], training, held, predictions, picked)'
RECORD = "    def record(np, fold, pairs, train, held, predict, params):"
PAIR = "            train_delta, held_delta = diffs(train), diffs(held)"
ENV = '    env = {"__name__": "instrumented", "collect_zero": record}'


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return value


def main(census, initial, supplements, orion, width, scalar):
    path = scalar/"zero.py"
    source = pinned(path, CODE).decode()
    for site in (CALL, RECORD, PAIR, ENV):
        if source.count(site) != 1:
            raise ValueError("Unexpected scalar-zero code")
    prior = json.loads(pinned(scalar/"riscontro.json", REPORT))
    collected = {}

    def record_affine(np, fold, pair, train, held, stars, train_delta, held_delta):
        if len(train) != len(held) or len(held) != 15 or set(train) & set(held):
            raise ValueError("Unexpected selection")
        t = np.array([stars[i] for i in train])
        h = np.array([stars[i] for i in held])
        center, width = t.mean(axis=0), t.std(axis=0)
        if not (width > 0).all():
            raise ValueError("Incorrect training geometry")
        basis_t = np.column_stack((np.ones(len(t)), (t-center)/width))
        basis_h = np.column_stack((np.ones(len(h)), (h-center)/width))
        u, s, vh = np.linalg.svd(basis_t, full_matrices=False)
        if s[-1]/s[0] <= 1e-12:
            raise ValueError("Rank refusal")
        raw_inverse = (vh.T/s)@u.T
        leverage_t = ((basis_t@raw_inverse)**2).sum(axis=1)
        leverage_h = ((basis_h@raw_inverse)**2).sum(axis=1)
        if abs(leverage_t.sum()-3) > 1e-10:
            raise ValueError("Training leverage does not match affine rank")
        cases = {}
        for mode, train_difference in train_delta.items():
            coef = raw_inverse @ train_difference
            affine = np.abs(held_delta[mode] - basis_h@coef)
            scalar = np.abs(held_delta[mode] - np.median(train_difference))
            cases[mode] = dict(
                constant=dict(median=float(np.median(scalar)),p90=float(np.quantile(scalar,.90))),
                affine=dict(median=float(np.median(affine)),p90=float(np.quantile(affine,.90))),
                gradientMagPerDegree=(coef[1:]/width).tolist(),
                trainingRmsAffine=float(np.sqrt(np.mean((train_difference-basis_t@coef)**2))),
                trainingRmsConstant=float(np.sqrt(np.mean((train_difference-np.median(train_difference))**2))))
        collected.setdefault(fold, []).append(dict(pair=pair, models=cases,
            aboveTrainingLeverage=int((leverage_h > leverage_t.max()).sum()),
            maximumHeldLeverage=float(leverage_h.max()), maximumTrainingLeverage=float(leverage_t.max())))

    text = source.replace(CALL, CALL[:-1] + ", stars)")
    text = text.replace(RECORD, RECORD[:-2] + ", stars):")
    text = text.replace(PAIR, PAIR + "\n            inspect_affine(np, fold, [a,b], train, held, stars, train_delta, held_delta)")
    env = {"__name__": "instrumented", "inspect_affine": record_affine}
    exec(compile(text, str(path), "exec"), env)
    replayed = env["main"](census, initial, supplements, orion, width)
    if replayed != prior or set(collected) != set(prior["folds"]):
        raise ValueError("Baseline photometry replay changed")
    combined = []
    for fold, rows in sorted(collected.items()):
        for row, original in zip(rows, prior["folds"][fold], strict=True):
            if row["pair"] != original["pair"]:
                raise ValueError("Paired nights changed")
            for mode,data in row["models"].items():
                reference = original["results"][mode]["methodTrainingZero"]
                if data["constant"]["median"] != reference["medianAbsolute"] or data["constant"]["p90"] != reference["p90Absolute"]:
                    raise ValueError("Constant baseline estimate changed")
                if data["trainingRmsAffine"] > data["trainingRmsConstant"]+1e-12:
                    raise ValueError("Affine fit did not minimize training RMS")
            combined.append(row)
    summary = {}
    for mode in combined[0]["models"]:
        values = [r["models"][mode] for r in combined]
        summary[mode] = {metric: dict(
            improved=sum(v["affine"][metric] < v["constant"][metric]-1e-12 for v in values),
            worsened=sum(v["affine"][metric] > v["constant"][metric]+1e-12 for v in values))
            for metric in ("median","p90")}
    return dict(schema="BKL046_ZTF_M20_AFFINE_TRAINING_ZERO_TRANSFER_V1", baselineExactReplay=True,
                trainingOnlyFit=True, pairFolds=len(combined),
                heldStarOccurrencesAboveTrainingLeverage=sum(r["aboveTrainingLeverage"] for r in combined),
                heldStarOccurrences=15*len(combined), folds=collected, summary=summary,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
