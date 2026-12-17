from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from statistics import median
import sys


def load_checked(path, pin):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"SHA-256 mismatch: {path}")
    return raw


def predict_plane(train, test, rows, xy):
    n = len(train)
    mx = sum(xy[i][0] for i in train) / n
    my = sum(xy[i][1] for i in train) / n
    dx = [xy[i][0] - mx for i in train]
    dy = [xy[i][1] - my for i in train]
    xx = sum(x*x for x in dx)
    yy = sum(y*y for y in dy)
    xy_cross = sum(x*y for x, y in zip(dx, dy, strict=True))
    determinant = xx*yy - xy_cross**2
    if n < 6 or determinant <= 1e-10:
        return None
    cols = list(zip(*(rows[i] for i in train), strict=True))
    results = {i: [] for i in test}
    for j, col in enumerate(cols):
        avg = sum(col) / n
        sxz = sum(x*(z-avg) for x, z in zip(dx, col, strict=True))
        syz = sum(y*(z-avg) for y, z in zip(dy, col, strict=True))
        bx = (yy*sxz - xy_cross*syz)/determinant
        by = (xx*syz - xy_cross*sxz)/determinant
        for i in test:
            x, y = xy[i]
            results[i].append(rows[i][j] - (avg + bx*(x-mx) + by*(y-my)))
    return results


def holdout(groups, rows, xy):
    if len(set(groups)) < 3:
        return None
    results = {}
    counts = []
    for group in sorted(set(groups)):
        test = [i for i, g in enumerate(groups) if g == group]
        train = [i for i, g in enumerate(groups) if g != group]
        pred = predict_plane(train, test, rows, xy)
        if pred is None:
            return None
        counts.append([len(train), len(test)])
        results.update(pred)
    return [results[i] for i in range(len(rows))], counts


def verify_existing(baseline, new):
    if any(abs(a-b) > 1e-12 for a, b in zip(baseline, new, strict=True)):
        raise ValueError("Archived Spearman coefficients differ")


def main(argv):
    lib = Path(argv[0])
    pin = argv[1]
    load_checked(lib, pin)
    spec = importlib.util.spec_from_file_location("repeatability", lib)
    repeat = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(repeat)
    archived = json.loads(load_checked(argv[2], "ab172d76ff4c98553e061f6cc07455bf928cc7ea4aa2f935c2b6dea61bffe68f"))
    hashes = archived["inputSha256"]
    center = json.loads(load_checked(argv[3], hashes["center"]))
    outer = json.loads(load_checked(argv[4], hashes["outer"]))
    results = {}
    checked = 0
    for field, info in archived["fields"].items():
        lookup = {tuple(r["tile"]): r["medianByExposure"] for r in center["fields"][field]["tiles"]}
        outer_patches = {tuple(p["patch"]): p for p in outer["fields"][field]["patches"]}
        rows = []
        for prior in info["patches"]:
            key = tuple(prior["patch"])
            external = outer_patches[key]
            xy = [tuple(r["tile"]) for r in external["subtiles"]]
            if [list(k) for k in xy] != prior["support"]:
                raise ValueError("Changed spatial support")
            hypotheses = dict(
                quadrant=[x//2 + 2*(y//2) for x, y in xy],
                row=[y for _, y in xy],
                column=[x for x, _ in xy],
            )
            p = dict(patch=prior["patch"], support=prior["support"], raw={
                region: {k: median(r[2] for r in v) if v else None for k, v in prior[region].items()}
                for region in ("center", "outer")
            }, holdouts={})
            for mode, groups in hypotheses.items():
                a = holdout(groups, [lookup[k] for k in xy], xy)
                b = holdout(groups, [r["medianByExposure"] for r in external["subtiles"]], xy)
                if a is None or b is None:
                    p["holdouts"][mode] = None
                    continue
                ca, _ = repeat.compare(a[0], info["exposuresCenter"], info["sharedSkyMapperEpochs"])
                cb, ordered = repeat.compare(b[0], info["exposuresOuter"], info["sharedSkyMapperEpochs"])
                if mode == "quadrant" and external["heldOutMatchedEpochs"] is not None:
                    verify_existing(external["heldOutMatchedEpochs"], ordered)
                    checked += 1
                p["holdouts"][mode] = dict(foldsTrainTest=a[1], center=ca, outer=cb)
            rows.append(p)
        results[field] = rows
    report = dict(schema="BKL046_SKYMAPPER_DECAM_MATCHED_PLANAR_HOLDOUT_V1",
                  repeatabilityScriptSha256=pin, validatedArchivedOuterQuadrants=checked,
                  inputSha256=hashes, fields=results, scientificClosures=0, pixInsightStarted=False)
    with Path(argv[5]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
    for field, patches in results.items():
        for mode in ("quadrant", "row", "column"):
            keep = [p for p in patches if p["holdouts"][mode] is not None]
            print(field, mode, "n", len(keep))
            for key in ("cross", "decam", "skyMapper"):
                if not keep or not keep[0]["holdouts"][mode]["center"][key]:
                    continue
                for region in ("center", "outer"):
                    res = [median(r[2] for r in p["holdouts"][mode][region][key]) for p in keep]
                    raw = [p["raw"][region][key] for p in keep]
                    print(key, region, round(median(raw), 4), round(median(res), 4),
                          sum(v > 0 for v in res), sum(v < 0 for v in res))


if __name__ == "__main__":
    main(sys.argv[1:])

