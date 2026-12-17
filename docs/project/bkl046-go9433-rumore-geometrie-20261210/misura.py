"""Extend the pinned physical noise comparison while replaying v487."""

from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "78fcfafe88c47eedb1b349fe5c82c4fd6b7e8c1d05fa8b2a340ec96c6c947a2d"
PREDECESSOR = "8e98f11daf221921df7e44f48b0ba54a0c52d395e4a2c613cdb67402bb38d360"
REFERENCE = "420888313c5520a355b26a434716b634e25d98ed69738e4e157b4154d2ff9ef5"
SHAPES = ((1, 1), (1, 4), (4, 1), (2, 2), (4, 4), (8, 8))
MODES = ("nearest", "bilinear")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def measure_shapes(api, collected, first, second, keep, mode):
    baseline = api["original_read_mode"](first, second, keep, mode)
    np, side = api["np"], api["SIDE"]
    a, b = first[mode], second[mode]
    weights = (a * first[3], b * second[3])
    residual = np.sum(a * first[2], axis=1) - np.sum(b * second[2], axis=1)
    residual -= np.median(residual[keep])
    sigma = np.sqrt(np.sum(weights[0] ** 2 + weights[1] ** 2, axis=1))
    samples = {}
    for height, width in SHAPES:
        blocks = {}
        for top in range(0, side, height):
            for left in range(0, side, width):
                ids = ((top + np.arange(height))[:, None] * side + left + np.arange(width)).ravel()
                if not keep[ids].all():
                    continue
                numerator = float(residual[ids].sum())
                diagonal = float(np.linalg.norm(sigma[ids]))
                full = np.hypot(*(api["aperture_sigma"](frame[1][ids].ravel(), weight[ids].ravel())
                                  for frame, weight in zip((first, second), weights)))
                blocks[top, left] = [numerator / diagonal, numerator / full, float(full / diagonal)]
        samples[height, width] = blocks
    if list(samples[4, 4].values()) != baseline["blocks"]:
        raise ValueError("4x4 blocks differ from the predecessor")
    collected[MODES[mode - 4]].append(samples)
    return baseline


def statistics(api, rows):
    if not rows:
        return {"blocks": 0}
    array = api["np"].array(rows)
    return {"blocks": len(rows), "diagonalMad": api["mad"](array[:, 0]),
            "reuseMad": api["mad"](array[:, 1]),
            "medianPredictedFactor": float(api["np"].median(array[:, 2]))}


def summarize(api, tiles, ordinary):
    def report(rows):
        pooled = [block for tile in rows for block in tile]
        return {"pooled": statistics(api, pooled),
                "byTile": [statistics(api, tile) for tile in rows]}

    separate = {f"{h}x{w}": report([list(tile[h, w].values()) for tile in tiles])
                for h, w in SHAPES}
    common = {}
    for h, w in ((1, 4), (4, 1)):
        rows = [[tile[h, w][top + dy, left + dx] for top, left in tile[4, 4]
                 for dy in range(0, 4, h) for dx in range(0, 4, w)] for tile in tiles]
        if sum(map(len, rows)) != ordinary["completeBlocks"] * 4:
            raise ValueError("Matched support changed")
        common[f"{h}x{w}"] = report(rows)
    return {"allCompleteBlocks": separate, "stripsOnCommon4x4Support": common}


def main():
    if digest(ROOT / "PROTOCOLLO.md") != PLAN:
        raise ValueError("Geometry protocol changed")
    source = ROOT.parent / "BKL046-GO9433-Rumore-Covarianza-20261210" / "misura.py"
    if digest(source) != PREDECESSOR:
        raise ValueError("Pinned predecessor changed")
    api = {"__name__": "__main__", "__file__": str(source)}
    collected = {mode: [] for mode in MODES}
    api["read_mode"] = lambda first, second, keep, mode: measure_shapes(
        api, collected, first, second, keep, mode)
    code = source.read_text(encoding="utf-8").replace(
        "def read_mode(first,second,keep,k):", "def original_read_mode(first,second,keep,k):", 1)
    archive, a8, runtime, scipy, output = sys.argv[1:]
    output = Path(output)
    replay = output.with_name(output.stem + "-v487.json")
    sys.argv = [str(source), archive, a8, runtime, scipy, str(replay)]
    exec(compile(code, str(source), "exec"), api)
    if digest(replay) != REFERENCE:
        raise ValueError("Exact predecessor readback failed")
    reference = json.loads(replay.read_bytes())
    centers = [row["centerXY"] for row in reference["rows"] if row["status"] == "diagnostic-counts"]
    if len(centers) != 25 or any(len(collected[mode]) != len(centers) for mode in MODES):
        raise ValueError("Common coverage changed")
    report = {"schema": "BKL046_GO9433_PHYSICAL_RESAMPLING_GEOMETRIES_V1",
              "pinnedPredecessorSha256": PREDECESSOR, "exactReplaySha256": REFERENCE,
              "protocolSha256": PLAN, "tileCentersXY": centers, "scientificClosures": 0,
              "nativeExecutions": 0,
              "modes": {mode: summarize(api, collected[mode], reference["summary"][mode])
                        for mode in MODES}}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
