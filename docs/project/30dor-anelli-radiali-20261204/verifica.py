"""Measure radial sensitivity on the original common image support."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

CODE = "85e9d5d2ae013de56d4ab28d1f8c0fcc95ad8d310c1d9e4a9ef908b3b2092443"
REPORT = "51e3ba17bc2840e2e256754a0a70b19ad1c120fe24cfa4bac4a102e365dca59a"
BANDS = (("full", 6, 8, True), ("inner", 6, 7, False), ("outer", 7, 8, True),
         ("middle", 6.5, 7.5, True))


def read_pin(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Different pinned bytes for {path.name}")
    return raw


def assess(rad, mask, aa, images, chosen, scales, np):
    tiles = {name: image for name, image in images.items() if name.startswith("LMC_")}
    if len(tiles) != 2 or set(scales) != {"unit", "east", "west"}:
        raise ValueError("Unexpected product or scaling set")
    left, right = chosen["DECam-N662"]
    models = {name: np.where(np.isfinite(left), left, right * scale)
              for name, scale in scales.items()}
    combined = {**tiles, **models}
    mean = {name: float(np.mean(value[aa])) for name, value in combined.items()}
    out = {}
    membership = {}
    for label, lo, hi, inclusive in BANDS:
        rim = (lo <= rad) & ((rad <= hi) if inclusive else (rad < hi))
        membership[label] = rim
        observed = rim & mask
        count, total = int(observed.sum()), int(rim.sum())
        if not total:
            raise ValueError("Empty geometric annulus")
        signs = {}
        if 2 * count >= total:
            signs = {name: mean[name] - float(np.median(value[observed]))
                     for name, value in combined.items()}
        out[label] = dict(commonPixels=count, geometricPixels=total,
                          passedCommonSupport=2 * count >= total, matchedContrasts=signs)
    if np.any(membership["inner"] & membership["outer"]) or not np.array_equal(
            membership["inner"] | membership["outer"], membership["full"]):
        raise ValueError("Disjoint radial regions did not partition the original annulus")
    return out


def main():
    directory, runtime, support, archive = map(Path, sys.argv[1:])
    parent = archive / "BKL046-30Dor-MUSE-contrasto-pose-brevi-20261203"
    src = parent / "confronta.py"
    code = read_pin(src, CODE).decode()
    expected = json.loads(read_pin(parent / "riscontro.json", REPORT))
    anchor = "                cases.append(record)"
    if code.count(anchor) != 1:
        raise ValueError("Replay boundary changed")
    code = code.replace(anchor, "                    record['radial'] = assess(rad, mask, aa, im, chosen, scales, np)\n" + anchor)
    code, marker, _ = code.partition('    with (directory/"riscontro.json").open')
    if not marker:
        raise ValueError("Report boundary changed")
    scope = {"__file__": str(src), "assess": assess}
    exec(compile(code + "    return result\n", str(src), "exec"), scope)
    report = scope["main"]()
    tested = []
    summary = {label: Counter() for label, *_ in BANDS}
    summaries_by_pair = {}
    for row in report["rows"]:
        bands = row.pop("radial", None)
        if bands is None:
            continue
        baseline = {name: value for name, value in row["observed"].items() if name.startswith("LMC_")}
        baseline.update({label: items["DECam-N662"] for label, items in row["synthetic"].items()})
        if bands["full"]["matchedContrasts"] != baseline:
            raise ValueError("Original contrast changed")
        group = "/".join(row["pair"]) + f":{row['radius']}"
        if group not in summaries_by_pair:
            summaries_by_pair[group] = {label: Counter() for label, *_ in BANDS}
        for name, values in bands.items():
            for counter in (summary[name], summaries_by_pair[group][name]):
                counter["cases"] += 1
                if values["passedCommonSupport"]:
                    counter["passed"] += 1
                    c = values["matchedContrasts"]
                    tile = [v for k, v in c.items() if k.startswith("LMC_")]
                    model = [c[k] for k in ("unit", "east", "west")]
                    counter["allTilesNegative"] += all(v < 0 for v in tile)
                    counter["allModelsPositive"] += all(v > 0 for v in model)
                    counter["oppositeSignsAllVariants"] += all(a * b < 0 for a in tile for b in model)
                    counter["anyContrastSignChangeFromHistorical"] += any(c[k] * baseline[k] <= 0 for k in baseline)
        tested.append(dict(pair=row["pair"], radius=row["radius"], wfc3=row["wfc3"], bands=bands))
    if report != expected or len(tested) != 44:
        raise ValueError("Historical 44-case report did not replay exactly")
    result = dict(schema="BKL046_30DOR_RADIAL_RIM_REPLAY_V1", historicalReportSha256=REPORT,
                  bandSpecification=BANDS, halfCommonSupportRequired=True, summary=summary,
                  byPairAndAperture=summaries_by_pair, cases=tested, scientificClosures=0,
                  absolutePhotometryQualified=False, nativeExecutions=0)
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()