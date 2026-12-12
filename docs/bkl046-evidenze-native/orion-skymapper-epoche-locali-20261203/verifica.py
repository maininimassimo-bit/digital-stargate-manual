from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from statistics import median
import sys


def load(path, expected):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch: {path}")
    return raw


def import_checked(path, pin, name):
    load(path, pin)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def medians(data):
    epochs = sorted({row[0] for row in data["cross"]})
    return {
        "crossByEpoch": {
            epoch: median(row[2] for row in data["cross"] if row[0] == epoch)
            for epoch in epochs
        },
        "skyMapperPair": data["skyMapper"][0][2],
        "decamPairsMedian": median(row[2] for row in data["decam"]),
    }


def check_pairs(actual, expected):
    a = {tuple(row[:2]): row[2] for row in actual}
    b = {tuple(row[:2]): row[2] for row in expected}
    if set(a) != set(b) or any(abs(a[k] - b[k]) > 1e-12 for k in a):
        raise ValueError("Shared reference epoch does not reproduce")


def main(argv):
    inputs = {
        "repeatVerifier": "58c7554264006b4f0b71413b972ef835564216ea5b8d4dc37162ce79db29415a",
        "planeVerifier": "3db17eb7b22d8dbbaa292a9e3eda7faf7b9dadcb29d39c3af807a0b453e861fb",
        "repeatReport": "ab172d76ff4c98553e061f6cc07455bf928cc7ea4aa2f935c2b6dea61bffe68f",
        "planeReport": "a1726cefff51a44acfbc8b3a5cdff3ff8c1a79ea726eb8cc6f66325fbb8ec820",
        "center": "c39ad9cf7d854c439bceab8dcefae954894fe04ccd1a179f87fafbae4c28ac56",
        "outer": "5b28b3f0efe0321d006ca11a2171ddc0aa246ee0d0b4eccf7e8e6f5b3ba32af4",
    }
    repeat = import_checked(argv[0], inputs["repeatVerifier"], "repeat")
    planar = import_checked(argv[1], inputs["planeVerifier"], "planar")
    prior = json.loads(load(argv[2], inputs["repeatReport"]))["fields"]["Orion"]
    plane = json.loads(load(argv[3], inputs["planeReport"]))["fields"]["Orion"]
    center = json.loads(load(argv[4], inputs["center"]))["fields"]["Orion"]
    outer = json.loads(load(argv[5], inputs["outer"]))["fields"]["Orion"]
    one_epoch, = prior["sharedSkyMapperEpochs"]
    names = {region: prior[key] for region, key in
             (("center", "exposuresCenter"), ("outer", "exposuresOuter"))}
    index_center = {tuple(row["tile"]): row["medianByExposure"] for row in center["tiles"]}
    index_outer = {tuple(row["patch"]): row["subtiles"] for row in outer["patches"]}
    index_plane = {tuple(row["patch"]): row for row in plane}
    epochs = {region: [repeat.epoch(v) for v in group[:-4]] for region, group in names.items()}
    for region, obs in epochs.items():
        if len(set(obs)) != 2 or one_epoch not in obs:
            raise ValueError(f"Expected two distinct epochs in {region}")
    all_patches = []
    for archived in prior["patches"]:
        key = tuple(archived["patch"])
        tiles = [tuple(k) for k in archived["support"]]
        outer_tiles = index_outer[key]
        if tiles != [tuple(row["tile"]) for row in outer_tiles]:
            raise ValueError("Unmatched support")
        measurements = dict(center=[index_center[k] for k in tiles],
                            outer=[row["medianByExposure"] for row in outer_tiles])
        result = dict(patch=list(key), support=archived["support"], regions={})
        for region, rows in measurements.items():
            residual, counts = planar.holdout([x for x, _ in tiles], rows, tiles)
            result["regions"][region] = {}
            archived_holdout = index_plane[key]["holdouts"]["column"][region]["cross"]
            for model, matrix, expectation in (
                ("raw", rows, archived[region]["cross"]),
                ("holdoutColumns", residual, archived_holdout),
            ):
                full, _ = repeat.compare(matrix, names[region], epochs[region])
                check_pairs([row for row in full["cross"] if row[0] == one_epoch], expectation)
                result["regions"][region][model] = dict(pairs=full, summary=medians(full))
            result["regions"][region]["foldsTrainTest"] = counts
        all_patches.append(result)
    report = dict(schema="BKL046_ORION_LOCAL_SKYMAPPER_SECOND_EPOCH_V1", inputSha256=inputs,
                  sharedEpoch=one_epoch, namesByRegion=names, epochsByRegion=epochs,
                  patches=all_patches, scientificClosures=0, pixInsightStarted=False)
    with Path(argv[6]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
    for p in all_patches:
        print(p["patch"])
        for region, item in p["regions"].items():
            print(region, item["raw"]["summary"], item["holdoutColumns"]["summary"])


if __name__ == "__main__":
    main(sys.argv[1:])

