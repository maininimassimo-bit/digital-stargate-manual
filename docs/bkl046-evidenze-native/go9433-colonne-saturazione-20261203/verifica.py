"""Compare fixed-center wing photometry after excluding full-well bleed columns."""
from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE = "bb196c0ed5dfd053263172dd8294936671baf11afcc591f1af845a3e0f06a3d8"
BASELINE = "ec2750ea18e20edb8459e2c33e1b43424ffe29b6c32a568b98d5d395cfd1e7b1"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Different input {path.name}")
    return raw


def exclusions(np, dq, x, y, dx, dy, annulus):
    patch = dq[y-6:y+7, x-6:x+7]
    saturated = ((patch & 256) != 0) & (dx**2 + dy**2 <= 36)
    columns = np.unique(dx[saturated])
    return {
        "columns": columns.tolist(),
        "oneColumnCollar": sorted({int(x)+offset for x in columns for offset in (-1, 0, 1)}),
        "offsets": dx[annulus].tolist(),
    }


def experiment(np, methods, model, records, stamps, labels, estimate, summarize):
    results = {}
    for root, visit in labels.items():
        rows = {}
        for rule in ("columns", "oneColumnCollar"):
            pairs, support, columns_excluded = [], [], []
            missing_columns = 0
            for record in records:
                short, long = stamps[root][record["sourceOrdinal"]]
                found = long["bleed"]["columns"]
                if not found:
                    missing_columns += 1
                    continue
                valid_before = short["good"] & long["good"]
                valid_after = valid_before & ~np.isin(long["bleed"]["offsets"], long["bleed"][rule])
                support.append(int(valid_after.sum()))
                columns_excluded.append(len(long["bleed"][rule]))
                short_before = estimate(np, methods, model, short, valid_before, False)
                long_before = estimate(np, methods, model, long, valid_before, False)
                short_after = estimate(np, methods, model, short, valid_after, False)
                long_after = estimate(np, methods, model, long, valid_after, False)
                if any(value is None for value in (short_before, long_before, short_after, long_after)):
                    continue
                baseline = long_before / short_before / 34 - 1
                exclusion = long_after / short_after / 34 - 1
                aperture = record[visit]["ratioNormalized"] - 1
                pairs.append((baseline, exclusion, aperture))
            rows[rule] = {
                "candidateSources": len(records),
                "noBleedColumns": missing_columns,
                "pairedSources": len(pairs),
                "unmeasured": len(records) - len(pairs),
                "minimumRemainingWingPixels": min(support),
                "minimumMaskedColumns": min(columns_excluded),
                "maximumMaskedColumns": max(columns_excluded),
                "baselineWing": summarize(np, [before for before, _, _ in pairs]),
                "excludedWing": summarize(np, [after for _, after, _ in pairs]),
                "chargeAperture": summarize(np, [aperture for _, _, aperture in pairs]),
                "exclusionImproved": sum(abs(after) < abs(before) for before, after, _ in pairs),
                "exclusionWorsened": sum(abs(after) > abs(before) for before, after, _ in pairs),
            }
        results[visit] = rows
    return results


def run(source, baseline, inputs, replica):
    program = pinned(source, SOURCE).decode()
    prior = json.loads(pinned(baseline, BASELINE))
    edits = {
        '        "good": dq[y-6:y+7, x-6:x+7][annulus] == 0,':
            '        "good": dq[y-6:y+7, x-6:x+7][annulus] == 0,\n'
            '        "bleed": exclusions(np, dq, x, y, dx, dy, annulus),',
        '    with output.open("x", encoding="utf-8", newline="\\n") as stream:':
            '    EXCLUSIONS.update(experiment(np, methods, model, cohort, stamps, LABELS, estimate, summarize))\n'
            '    with output.open("x", encoding="utf-8", newline="\\n") as stream:',
        '"STAMPS": {}, "wing_stamp": stamp, "print": lambda *_: None}':
            '"STAMPS": {}, "wing_stamp": stamp, "exclusions": exclusions, "print": lambda *_: None}',
    }
    for before, after in edits.items():
        if program.count(before) != 1:
            raise ValueError("Frozen experiment differs")
        program = program.replace(before, after)
    namespace = {"__name__": "pinned_wing_experiment", "__file__": str(source),
                 "EXCLUSIONS": {}, "experiment": experiment, "exclusions": exclusions}
    exec(compile(program, str(source), "exec"), namespace)
    namespace["main"](*inputs, replica)
    if json.loads(replica.read_bytes()) != prior:
        raise ValueError("Wing baseline did not reproduce")
    return {
        "schema": "BKL046_GO9433_SATURATION_BLEED_COLUMN_EXCLUSION_V1",
        "baselineSha256": BASELINE,
        "sourceSha256": SOURCE,
        "baselineReproduced": True,
        "centers": "Fixed to the original registration",
        "columnSource": "Offsets of long-exposure DQ 256 pixels within radius 6",
        "visits": namespace["EXCLUSIONS"],
        "absoluteFluxVerified": False,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }


if __name__ == "__main__":
    source, baseline, *inputs, replica, out = map(Path, sys.argv[1:])
    result = run(source, baseline, inputs, replica)
    with out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
