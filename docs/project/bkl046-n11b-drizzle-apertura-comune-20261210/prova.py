"""Split the controlled gap effect into aperture eligibility and coadded signal."""

import argparse
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-N11B-Drizzle-Pesi-Lacune-20261210"
DRIVER_SHA = "44540251bcbb172fe03c464682262dcbe44662e45258b3f67759ca177fcef28c"
REPORT_SHA = "1ad59e392f2a3f5f2dc5e8b562c1bc9c6a67ab21938bf40518acb396d7afd4a7"


def pinned(name, digest):
    raw = (PRIOR / name).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen predecessor differs: {name}")
    return raw


def evaluate(base, runtime, engine, archive):
    driver = pinned("misura.py", DRIVER_SHA).decode("utf-8")
    reference = json.loads(pinned("riscontro.json", REPORT_SHA))
    records = []

    def compare(source, band, selected, scale, pixfrac, alignment, phase, coadd,
                profile, normalization, layout, policy, threshold, common, modes, decisions):
        np = scope["np"]
        keys = scope["WEIGHTS"]
        # A zero-width deletion window outside every stamp leaves the original
        # DQ and ERR eligibility intact while reusing the coaddition path.
        end = max(frame["weights"].shape[1] for frames in selected.values() for frame in frames)
        originals = {}
        for key in keys:
            products, removed = scope["weighted_products"](
                selected, (end, end), key, coadd, scale, pixfrac, alignment, phase, normalization
            )
            if any(removed):
                raise ValueError("Original control lost valid inputs")
            originals[key] = products
        original_support = np.logical_and.reduce([
            (ctx >= threshold) & (weight > 0) & np.isfinite(image)
            for products in originals.values() for image, weight, ctx in products
        ])
        joint = common & original_support

        def measure(products):
            visits = [profile(image, np.where(joint, weight, 0), scale, phase)
                      for image, weight, _ in products]
            reasons = [reason for _, reason in visits]
            delta = None if any(reason is not None for reason in reasons) else float(
                100 * (visits[1][0][1] - visits[0][0][1])
            )
            return {"deltaPp": delta, "exclusions": reasons}

        records.append({
            "key": [source, band, scale, pixfrac, alignment, phase, policy, layout],
            "originalOnJoint": {key: measure(originals[key]) for key in keys},
            "gapsOnJoint": {key: measure(modes[key]) for key in keys},
            "gapsOwnSupport": decisions,
            "pixelsExcludedFromGapSupport": int(np.count_nonzero(common & ~joint)),
        })

    boundary = "                records.append(dict(source=source,filter=band,"
    if driver.count(boundary) != 1:
        raise ValueError("Frozen experiment interface differs")
    driver = driver.replace(boundary, (
        "                compare(source,band,selected,scale,pixfrac,alignment,phase,coadd,profile,"
        "normalization,layout,policy,threshold,common,modes,decisions)\n"
        + boundary
    ))
    scope = {"__name__": "frozen_gaps", "__file__": str(PRIOR / "misura.py"), "compare": compare}
    exec(compile(driver, "pinned-gap-control", "exec"), scope)
    if scope["evaluate"](base, runtime, engine, archive) != reference:
        raise ValueError("Frozen comparison did not reproduce")
    original_rows = json.loads(scope["fixed"](
        base / scope["WEIGHT_SOURCE"] / "riscontro.json", scope["OLD_SHA"]
    ))["results"]
    original_by_key = {tuple(row[key] for key in scope["KEYS"]): row for row in original_rows}
    if len(records) != 384 or len({tuple(row["key"]) for row in records}) != len(records):
        raise ValueError("Unpaired experiment roster")

    paired = {key: [] for key in scope["WEIGHTS"]}
    for row in records:
        prior = original_by_key[tuple(row["key"][:-1])]
        for key in paired:
            values = (
                prior["modes"][key]["deltaPercentagePoints"],
                row["originalOnJoint"][key]["deltaPp"],
                row["gapsOnJoint"][key]["deltaPp"],
                row["gapsOwnSupport"][key]["deltaPercentagePoints"],
            )
            if all(value is not None for value in values):
                paired[key].append(values)
    summary = {}
    for key, values in paired.items():
        if not values:
            raise ValueError("No complete four-way comparisons")
        summary[key] = {
            "paired": len(values),
            "ownSupportSignChanges": sum((a > 0) != (d > 0) for a, b, c, d in values),
            "originalSupportSignChanges": sum((a > 0) != (b > 0) for a, b, c, d in values),
            "matchedSupportSignChanges": sum((b > 0) != (c > 0) for a, b, c, d in values),
            "gapSupportSignChanges": sum((c > 0) != (d > 0) for a, b, c, d in values),
            "sameSupportDeltaRangePp": [min(c - b for a, b, c, d in values),
                                        max(c - b for a, b, c, d in values)],
        }
    return {"schema": "BKL046_N11B_GAPS_MATCHED_APERTURE_V1", "baselineSha256": REPORT_SHA,
            "summary": summary, "cases": records, "scientificClosure": False, "nativeExecutions": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "runtime", "engine", "archive", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    report = evaluate(args.base, args.runtime, args.engine, args.archive)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
