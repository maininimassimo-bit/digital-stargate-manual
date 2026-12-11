import json
import math
import sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import mean, median

PINS = {
    "GD153": "c08da38fbf87080791edbdf78b11b14f5255d63d917e4a42aafbc47c1c7b564d",
    "GRW70": "5d7dacaf43fedd3211f73e33cf285b2d0e07a54d74bbf4a0818eb160ce2bc51e",
}
MODES = ("official", "filter002", "qe002", "both002")
COLORS = ("F438W-F606W", "F606W-F814W", "F438W-F814W")


def analyze(paths):
    visits = defaultdict(lambda: defaultdict(list))
    max_closure = 0.0
    for (star, pin), path in zip(PINS.items(), paths, strict=True):
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError(f"Unexpected input for {star}")
        groups = defaultdict(dict)
        for row in json.loads(raw)["rows"]:
            if row["chip"] != 1:
                continue
            visit = row.get("physicalVisit", row["visit"])
            key = (row["radiusPx"], visit, row["visit"])
            if row["color"] in groups[key] or set(row["epochResidualMmag"]) != set(MODES):
                raise ValueError(f"Unexpected residual row for {key}")
            groups[key][row["color"]] = row["epochResidualMmag"]
        for (radius, visit, _), colors in groups.items():
            if set(colors) != set(COLORS):
                raise ValueError(f"Incomplete color triplet for {visit}")
            for mode in MODES:
                x, y, z = (colors[color][mode] for color in COLORS)
                closure = abs(x + y - z)
                if not math.isfinite(closure) or closure > 1e-6:
                    raise ValueError(f"Inconsistent color triplet for {visit}")
                max_closure = max(max_closure, closure)
                score = math.hypot(x / math.sqrt(2), (x + 2 * y) / math.sqrt(6))
                visits[radius][(star, visit, mode)].append(score)

    if set(visits) != {5, 10}:
        raise ValueError("Unexpected apertures")
    apertures = {}
    for radius, rows in sorted(visits.items()):
        keys = sorted({(star, visit) for star, visit, _ in rows})
        for star in PINS:
            if sum(s == star for s, _ in keys) != 2:
                raise ValueError(f"Expected two physical visits for {star}")
        values = {}
        for star, visit in keys:
            scores = {mode: rows[(star, visit, mode)] for mode in MODES}
            if any(len(v) != (2 if star == "GD153" else 1) for v in scores.values()):
                raise ValueError(f"Unexpected dither count for {visit}")
            values[f"{star}/{visit}"] = {mode: median(v) for mode, v in scores.items()}

        def means(ids):
            return {mode: mean(values[i][mode] for i in ids) for mode in MODES}

        def evaluate(training, held_out):
            training_means = means(training)
            selected = min(MODES, key=training_means.get)
            tested = means(held_out)
            return dict(selected=selected, heldOutScore=tested[selected],
                        heldOutOfficial=tested["official"],
                        delta=tested[selected] - tested["official"])

        apertures[radius] = dict(
            visitScores=values,
            meanScore=means(values),
            meanByStar={star: means([i for i in values if i.startswith(star + "/")]) for star in PINS},
            leaveOneVisitOut={i: evaluate([j for j in values if j != i], [i]) for i in values},
            leaveOneStarOut={
                star: evaluate([i for i in values if not i.startswith(star + "/")],
                               [i for i in values if i.startswith(star + "/")])
                for star in PINS
            },
        )
    return dict(schema="BKL046_WFC3_UVIS1_JOINT_COLOR_V1", inputs=PINS, chip=1,
                maximumClosureErrorMmag=max_closure, apertures=apertures,
                scientificClosures=0, nativeExecutions=0)


if __name__ == "__main__":
    gd, grw, output = map(Path, sys.argv[1:])
    report = analyze((gd, grw))
    raw = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as file:
            file.write(raw)
    print(sha256(raw).hexdigest())
