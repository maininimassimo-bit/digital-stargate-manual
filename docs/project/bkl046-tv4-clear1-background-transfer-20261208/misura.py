"""Apply the RED aperture geometry to the distinct TV4 CLEAR1 acquisition."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
from statistics import median
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def exact(path, digest):
    data = path.read_bytes()
    require(sha(data) == digest, f"SHA256 {path.name}")
    return data


def inputs(root, plan, np, fits):
    design = json.loads(exact(root / "protocollo.json", plan["clearProtocolSha256"]))
    capture = json.loads(exact(root / "acquisizione.json", plan["clearCaptureSha256"]))
    require(capture["designSha256"] == plan["clearProtocolSha256"], "Capture design")
    index = {row["name"]: row for row in capture["files"]}
    require(len(index) == capture["verified"] == 24, "Capture cardinality")

    def get(name):
        pin = index[name]
        data = exact(root / "source" / name, pin["sha256"])
        require(len(data) == pin["byteLength"] and
                hashlib.md5(data, usedforsecurity=False).hexdigest() == pin["pdsMd5"], name)
        return data

    for run in plan["runs"]:
        scheduled = sorted(design["selected"][run], key=lambda row: row["utc"])
        require(len(scheduled) == 6 and all(row["utc"].startswith(plan["clearSession"]) for row in scheduled),
                f"{run} chronology")
        frames = []
        for row in scheduled:
            name = row["name"]
            label = get(name[:-3] + "lbl").decode("ascii")
            require(re.search(r'(?im)^\s*\^IMAGE\s*=\s*\(?\s*"' + re.escape(name) + r'"', label),
                    f"FITS label binding {name}")
            with fits.open(BytesIO(get(name)), memmap=False) as source:
                image = source[0].data
            require(image.shape == (1024, 1024), name)
            sl = slice(plan["edges"][0], plan["edges"][-1])
            region = image[sl, sl].astype(float)
            require(np.isfinite(region).all() and region.min() >= 0 and
                    region.max() < design["excludeAtOrAboveDn"], f"Unsupported exposure {name}")
            corrected = region.copy()
            split = 512 - plan["edges"][0]
            for y, overscan_y in ((slice(0, split), slice(2, 6)),
                                  (slice(split, None), slice(1018, 1022))):
                for x, overscan_x in ((slice(0, split), slice(64, 448)),
                                      (slice(split, None), slice(576, 960))):
                    corrected[y, x] -= np.median(image[overscan_y, overscan_x])
            frames.append((region, corrected))
        yield run, scheduled, frames


def metrics(np, tiles, variances, threshold):
    means = {key: value.mean() for key, value in tiles.items()}
    offsets = {name: [] for name in ("none", "allOtherTiles", "sameSensorRow", "sameSensorColumn")}
    counts = dict.fromkeys(offsets, 0)
    for (y, x), apertures in tiles.items():
        key = y, x
        pred = {
            "none": 0.0,
            "allOtherTiles": np.mean([m for k, m in means.items() if k != key]),
            "sameSensorRow": np.mean([m for (a, b), m in means.items() if a == y and b != x]),
            "sameSensorColumn": np.mean([m for (a, b), m in means.items() if a != y and b == x]),
        }
        sigma = np.sqrt(variances[key])
        require(np.isfinite(sigma) and sigma > 0, "Held variance")
        for model, guess in pred.items():
            offsets[model].append(float(abs(means[key] - guess)))
            counts[model] += int(np.count_nonzero(abs(apertures - guess) > threshold * sigma))
    return {name: dict(exceedanceCount=counts[name], medianAbsTilePedestalErrorDn=median(values))
            for name, values in offsets.items()}


def evaluate(plan, root, np, fits, aperture):
    edges = [i - plan["edges"][0] for i in plan["edges"]]
    reports = []
    for run, scheduled, frames in inputs(root, plan, np, fits):
        for mode, name in enumerate(plan["readoutModes"]):
            contrast = [(frames[j][mode] - frames[i][mode]) / np.sqrt(2) for i, j in plan["pairs"]]
            for phase in plan["phases"]:
                measures = [{(y, x): aperture(np, array[edges[y]:edges[y+1], edges[x]:edges[x+1]],
                                               plan["apertureSide"], *phase)
                             for y in range(3) for x in range(3)} for array in contrast]
                for held, tiles in enumerate(measures):
                    variance = {key: np.mean([m[key].var(ddof=1) for i, m in enumerate(measures) if i != held])
                                for key in tiles}
                    reports.append(dict(run=run, integrationMs=scheduled[0]["integrationMs"], mode=name,
                        phaseYX=phase, heldPair=held, primary=held == plan["primaryHeldPair"],
                        frames=[scheduled[k]["name"] for k in plan["pairs"][held]],
                        apertures=sum(len(values) for values in tiles.values()),
                        metrics=metrics(np, tiles, variance, plan["threshold"])))
    require(len(reports) == 48, "Incomplete scope")
    return dict(schema="BKL046_TV4_FLAT24_BACKGROUND_TRANSFER_RESULT_V1", distinctSession=plan["clearSession"],
                reusedPhasesAndPairRotations=True, exposures=reports, fitsVerified=12, labelsVerified=12,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    runtime, root, red, plan_path = map(Path, sys.argv[1:])
    plan = json.loads(exact(plan_path, "f61cce402f9a9f914738f0d0212d480e866b3712036b4453187b114b0ef2c983"))
    source = exact(red, plan["redApertureCodeSha256"])
    namespace = {"__name__": "pinned_red"}
    exec(compile(source, str(red), "exec"), namespace)
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits
    print(json.dumps(evaluate(plan, root, np, fits, namespace["aperture"]),
                     indent=2, sort_keys=True, allow_nan=False))
