import json
import math
import sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import mean

MODES = ("official", "filter002", "qe002", "both002")
X, Y, Z = "F438W-F606W", "F606W-F814W", "F438W-F814W"
UVIS2 = {"ibbsb0", "ibbsc0", "ibbsd5", "ibbse1", "ibbsj5", "ibbsz1"}


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected input: {path.name}")
    return json.loads(raw)


def averages(rows):
    return {mode: mean(row[mode] for row in rows.values()) for mode in MODES}


def top(scores):
    return min(MODES, key=scores.get)


def run(protocol, prior, grw):
    if (protocol["schema"] != "BKL046_WFC3_JOINT_COLOR_CROSS_CHIP_PROTOCOL_V1"
            or prior["chip"] != 1 or prior["scientificClosures"] or prior["nativeExecutions"]
            or grw["scientificClosures"] or grw["nativeExecutions"]):
        raise ValueError("Unexpected scope of inputs")
    grouped = defaultdict(dict)
    for row in grw["rows"]:
        if row["chip"] != 2:
            continue
        key = (row["radiusPx"], row["visit"])
        if row["color"] in grouped[key] or set(row["epochResidualMmag"]) != set(MODES):
            raise ValueError(f"Duplicate color or unexpected variant for {key}")
        grouped[key][row["color"]] = row["epochResidualMmag"]
    if set(grouped) != {(r, v) for r in (5, 10) for v in UVIS2}:
        raise ValueError("Unexpected held-out set")
    max_closure = 0.0
    results = {}
    for radius in (5, 10):
        training = prior["apertures"][str(radius)]["visitScores"]
        if len(training) != 4 or sum(i.startswith("GRW70/") for i in training) != 2:
            raise ValueError("Unexpected training set")
        selected = top(averages(training))
        evaluated = {}
        for visit in sorted(UVIS2):
            colors = grouped[radius, visit]
            if set(colors) != {X, Y, Z}:
                raise ValueError(f"Incomplete colors for {visit}")
            scores = {}
            for mode in MODES:
                x, y, z = (colors[c][mode] for c in (X, Y, Z))
                closure = abs(x + y - z)
                if not math.isfinite(closure) or closure > 1e-6:
                    raise ValueError(f"Color closure failure for {visit}")
                max_closure = max(max_closure, closure)
                scores[mode] = math.hypot(x / math.sqrt(2), (x + 2 * y) / math.sqrt(6))
            evaluated[visit] = scores
        held_mean = averages(evaluated)
        reverse = top(held_mean)
        grw_uvis1 = {k: v for k, v in training.items() if k.startswith("GRW70/")}
        first, second = protocol["nearEpochPair"]
        results[radius] = dict(
            trainingMean=averages(training), trainedModel=selected, heldOutMean=held_mean,
            heldOutScores=evaluated,
            winningModels={v: top(scores) for v, scores in evaluated.items()},
            heldOutDifferenceToTransferred={
                m: [row[m] - row[selected] for row in evaluated.values()] for m in MODES
            },
            reverseSameStandard=dict(selected=reverse, uvis1Score=averages(grw_uvis1)[reverse],
                                     uvis1Official=averages(grw_uvis1)["official"]),
            nearEpochPairScores={first: grw_uvis1[f"GRW70/{first}"], second: evaluated[second]},
        )
    return dict(schema="BKL046_WFC3_JOINT_COLOR_CROSS_CHIP_RESULT_V1",
                apertures=results, maximumClosureErrorMmag=max_closure,
                scientificClosures=0, nativeExecutions=0)


if __name__ == "__main__":
    protocol, prior, grw, output = map(Path, sys.argv[1:])
    pins = {
        "protocol": "075be97b3a82bd1b7ebeb347e8f555c4d079c5c486901d15aedf7f1cc0238a6b",
        "uvis1": "b3cdb6c8485d6fe969d6fb6300306f1169c9c810104a3bfa9c25bf337fe274ea",
        "grwEpoch": "5d7dacaf43fedd3211f73e33cf285b2d0e07a54d74bbf4a0818eb160ce2bc51e",
    }
    result = run(pinned(protocol, pins["protocol"]), pinned(prior, pins["uvis1"]),
                 pinned(grw, pins["grwEpoch"]))
    result["inputSha256"] = pins
    raw = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())
