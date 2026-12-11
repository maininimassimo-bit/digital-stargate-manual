"""Separate training-only pair zero from PSF width in the frozen M20 holdouts."""
from hashlib import sha256
import json
from pathlib import Path
import sys

CODE = "95e6341d7c987c78a8a6a1b236aeca457c03039b1ae059da041f25940b281c29"
REPORT = "2770245ec6b408766547de020655a5f32bf354fca37e9cd379766c04d9cb625a"
SITE = '            splits[f"{axis}-{name}"] = dict(held=len(held), training=len(training), factors=picked,'
CALL = """            collect_zero(np, f"{axis}-{name}", old["pairs"], training, held, predictions, picked)
"""
METHODS = ("empirical", "logWidth", "orionFactor", "localFactor")
SCHEMES = ("original", "sharedTrainingZero", "methodTrainingZero")


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return value


def main(census, initial, supplements, orion, width):
    path = width/"larghezza-m20.py"
    source = pinned(path, CODE).decode()
    if source.count(SITE) != 1:
        raise ValueError("Unexpected fold site")
    before = json.loads(pinned(width/"riscontro.json", REPORT))
    collected = {}

    def record(np, fold, pairs, train, held, predict, params):
        if len(train) != len(held) or len(held) != 15 or set(held) & set(train) or fold in collected:
            raise ValueError("Training/verification overlap")
        out = []
        for pair in pairs:
            a, b = pair["visits"]

            def diffs(subset):
                p, q = (predict(ref, subset, params[ref]) for ref in (a,b))
                return {mode: np.array([q[mode][i]["mag"]-p[mode][i]["mag"] for i in subset])
                        for mode in METHODS}

            train_delta, held_delta = diffs(train), diffs(held)
            shifts = {mode: float(np.median(values)) for mode,values in train_delta.items()}
            values = {}
            for mode, delta in held_delta.items():
                scores = {}
                for name, shift in zip(SCHEMES, (0., shifts["logWidth"], shifts[mode]), strict=True):
                    absolute = np.abs(delta - shift)
                    scores[name] = dict(medianAbsolute=float(np.median(absolute)),
                                        p90Absolute=float(np.quantile(absolute, .9)))
                values[mode] = scores
            out.append(dict(pair=[a,b], trainingZero=shifts, results=values))
        collected[fold] = out

    env = {"__name__": "instrumented", "collect_zero": record}
    exec(compile(source.replace(SITE, CALL + SITE), str(path), "exec"), env)
    replayed = env["main"](census, initial, supplements, orion)
    if replayed != before or set(collected) != set(before["localFolds"]):
        raise ValueError("Baseline holdouts changed")

    rows = []
    for fold, pairs in sorted(collected.items()):
        for original, row in zip(before["localFolds"][fold]["pairs"], pairs, strict=True):
            if row["pair"] != original["pair"]:
                raise ValueError("Different paired visits")
            for mode in METHODS:
                if row["results"][mode]["original"]["medianAbsolute"] != original["results"][mode]["repeatability"]["medianAbsolute"]:
                    raise ValueError("Unadjusted comparison changed")
            rows.append(row)
    summary = {}
    for scheme in SCHEMES:
        summary[scheme] = {}
        for mode in METHODS:
            rows_mode = [r["results"][mode][scheme] for r in rows]
            reference = [r["results"]["logWidth"][scheme] for r in rows]
            summary[scheme][mode] = {
                metric: dict(improved=sum(a[metric] < b[metric]-1e-12 for a,b in zip(rows_mode, reference,strict=True)),
                             worsened=sum(a[metric] > b[metric]+1e-12 for a,b in zip(rows_mode, reference,strict=True)))
                for metric in ("medianAbsolute","p90Absolute")}
    return dict(schema="BKL046_ZTF_M20_TRAINING_ONLY_PSF_ZERO_TRANSFER_V1", baselineExactReplay=True,
                trainingOnlyZero=True, pairFoldCount=len(rows), folds=collected, summary=summary,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
