"""Sensitivity of M20 spatial calibration to shared omitted visit pairs."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from statistics import median
import sys


MODES = ("empirical", "logWidth", "orionFactor", "localFactor")
METRICS = ("median", "p90")
TOLERANCE = 1e-12


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_source(base, key, pin):
    raw = (base / (key + ".json")).read_bytes()
    require(sha256(raw).hexdigest() == pin, "SOURCE_PIN:" + key)
    return json.loads(raw)


def index(folds, models_field, reference_field):
    by_fold = {}
    for fold_id, fold in folds.items():
        rows = fold["pairs"] if isinstance(fold, dict) else fold
        grouped = {}
        for row in rows:
            pair = tuple(row["pair"])
            require(len(pair) == 2 and pair not in grouped, "DUPLICATE_PAIR")
            grouped[pair] = {
                mode: {
                    metric: row[models_field][mode]["affine"][metric] -
                    row[models_field][mode][reference_field][metric]
                    for metric in METRICS
                }
                for mode in MODES
            }
        by_fold[fold_id] = grouped
    return by_fold


def aggregate(indexed, pairs):
    result = {}
    for mode in MODES:
        result[mode] = {}
        for metric in METRICS:
            deltas = [rows[pair][mode][metric] for rows in indexed.values() for pair in pairs]
            result[mode][metric] = dict(
                comparisons=len(deltas),
                improved=sum(delta < -TOLERANCE for delta in deltas),
                worsened=sum(delta > TOLERANCE for delta in deltas),
                medianDelta=median(deltas),
            )
    return result


def main(base):
    pins = json.loads((base.parent / "fonti.json").read_bytes())
    blocked = read_source(base, "blocked", pins["blocked"][2])
    interleaved = read_source(base, "study", pins["study"][2])
    require(interleaved["baselineExactReplay"] and interleaved["trainingOnlyFit"]
            and blocked["trainingOnlyFit"] and blocked["pairFolds"] == interleaved["pairFolds"] == 20
            and all(record["nativeExecutions"] == record["scientificClosures"] == 0
                    for record in (blocked, interleaved)), "SOURCE_SCOPE")
    tested = {
        "blocked": index(blocked["folds"], "models", "constant"),
        "interleaved": index(interleaved["interleavedFolds"], "results", "scalar"),
    }
    pairs = sorted(tested["blocked"]["ra-low"])
    require(len(pairs) == 5 and len({visit for pair in pairs for visit in pair}) == 10
            and all(len(folds) == 4 and all(set(rows) == set(pairs) for rows in folds.values())
                    for folds in tested.values()), "SHARED_SUPPORT")
    full = {split: aggregate(folds, pairs) for split, folds in tested.items()}
    for split, source in (("blocked", blocked["summary"]),
                          ("interleaved", interleaved["interleavedSummary"])):
        require(all(full[split][mode][metric][endpoint] == source[mode][metric][endpoint]
                    for mode in MODES for metric in METRICS
                    for endpoint in ("improved", "worsened")), "FULL_SCOPE_REPLAY")
    trials = []
    for count in (1, 2):
        for omitted in combinations(pairs, count):
            kept = [pair for pair in pairs if pair not in omitted]
            outcomes = {split: aggregate(folds, kept) for split, folds in tested.items()}
            trials.append(dict(omitted=omitted, retained=len(kept), outcomes=outcomes))
    summaries = {}
    for count in (1, 2):
        subset = [row for row in trials if len(row["omitted"]) == count]
        summaries[str(count)] = {}
        for mode in MODES:
            summaries[str(count)][mode] = {}
            for metric in METRICS:
                a = [row["outcomes"]["blocked"][mode][metric] for row in subset]
                b = [row["outcomes"]["interleaved"][mode][metric] for row in subset]
                summaries[str(count)][mode][metric] = dict(
                    interleavedWinsMore=sum(y["improved"] > x["improved"] for x, y in zip(a, b, strict=True)),
                    interleavedWinsFewer=sum(y["improved"] < x["improved"] for x, y in zip(a, b, strict=True)),
                    interleavedAffineMajority=sum(y["improved"] * 2 > y["comparisons"] for y in b),
                    interleavedAffineMedianNegative=sum(y["medianDelta"] < -TOLERANCE for y in b),
                )
    return dict(schema="BKL046_ZTF_M20_SHARED_PAIR_OMISSION_V1",
                nativeExecutions=0, scientificClosures=0, sourcePins=pins, full=full,
                leavePairsOut=trials, summary=summaries)


if __name__ == "__main__":
    result = main(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("xb") as stream:
        stream.write((json.dumps(result, indent=2, allow_nan=False, sort_keys=True) + "\n").encode())
