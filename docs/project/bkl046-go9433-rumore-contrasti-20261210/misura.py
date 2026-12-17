"""Compare matched signed spatial contrasts on the v489 physical inputs."""

from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "f4beff30fa40e45bcf2fe2b0904c0e45d9f0f2966da6dbc3fecb860d0e6288f4"
SOURCE = "82ac956fd226f91d22486fd5a4324fcab8579c5de1321d0e001338dead6523de"
REFERENCE = "1420b4298ae73e071b0f241cf506187955a7a57418025c1a5c7d87a703ce946f"


def contrasts(noise, first, second, keep, mode, baseline):
    np, side = noise["np"], noise["SIDE"]
    a, b = first[mode], second[mode]
    weights = (a * first[3], b * second[3])
    residual = np.sum(a * first[2], axis=1) - np.sum(b * second[2], axis=1)
    residual -= np.median(residual[keep])
    pixel_sigma = np.sqrt(np.sum(weights[0] ** 2 + weights[1] ** 2, axis=1))
    result = {}
    for size in (4, 8):
        dy, dx = np.indices((size, size))
        patterns = {"sum": np.ones_like(dx), "leftMinusRight": np.where(dx < size // 2, 1, -1),
                    "topMinusBottom": np.where(dy < size // 2, 1, -1),
                    "checkerboard": np.where((dx + dy) % 2, -1, 1),
                    "alternateRows": np.where(dy % 2, -1, 1),
                    "alternateColumns": np.where(dx % 2, -1, 1)}
        groups = {name: [] for name in patterns}
        for top in range(0, side, size):
            for left in range(0, side, size):
                ids = ((top + dy) * side + left + dx).ravel()
                if not keep[ids].all():
                    continue
                diagonal = float(np.linalg.norm(pixel_sigma[ids]))
                for name, grid in patterns.items():
                    signs = grid.ravel()
                    numerator = float((residual[ids] * signs).sum())
                    sigma = np.hypot(*(noise["aperture_sigma"](
                        frame[1][ids].ravel(), (weight[ids] * signs[:, None]).ravel())
                        for frame, weight in zip((first, second), weights)))
                    if not sigma > 0:
                        raise ValueError("Degenerate signed variance")
                    groups[name].append([numerator / diagonal, numerator / sigma, float(sigma / diagonal)])
        result[f"{size}x{size}"] = groups
    if result["4x4"]["sum"] != baseline["blocks"]:
        raise ValueError("Uniform sums differ from the predecessor")
    return result


def summarize(results, mad, np):
    def statistics(rows):
        if not rows:
            return {"completeBlocks": 0}
        data = np.asarray(rows)
        return {"completeBlocks": len(data), "diagonalMad": mad(data[:, 0]),
                "covarianceMad": mad(data[:, 1]), "medianExpectedFactor": float(np.median(data[:, 2]))}

    return {shape: {pattern: {
        "pooled": statistics([row for result in results for row in result[shape][pattern]]),
        "byTile": [statistics(result[shape][pattern]) for result in results],
    } for pattern in results[0][shape]} for shape in results[0]}


def main():
    if sha256((ROOT / "PROTOCOLLO.md").read_bytes()).hexdigest() != PLAN:
        raise ValueError("Frozen contrast protocol changed")
    source = ROOT.parent / "BKL046-GO9433-Rumore-340s-20261210/misura.py"
    code = source.read_bytes()
    if sha256(code).hexdigest() != SOURCE:
        raise ValueError("Frozen v489 source changed")
    source_text = code.decode()
    target = '        shifts = [api["np"].array(row["translationXY"]) for row in registrations]'
    if source_text.count(target) != 1:
        raise ValueError("v489 hook missing")
    hook = '        namespace["read_mode"] = wrap(namespace, namespace["read_mode"])\n'
    collected = {"nearest": [], "bilinear": []}
    measurement = {}

    def wrap(noise, original):
        measurement.update(mad=noise["mad"], np=noise["np"])

        def both(first, second, keep, mode):
            baseline = original(first, second, keep, mode)
            name = ("nearest", "bilinear")[mode - 4]
            collected[name].append(contrasts(noise, first, second, keep, mode, baseline))
            return baseline

        return both

    archive, raw_a8, runtime, scipy, output = sys.argv[1:]
    output = Path(output)
    replay = output.with_name(output.stem + "-v489.json")
    sys.argv = [str(source), archive, raw_a8, runtime, scipy, str(replay), "--wide"]
    scope = {"__file__": str(source), "__name__": "__main__", "wrap": wrap}
    exec(compile(source_text.replace(target, hook + target), str(source), "exec"), scope)
    if sha256(replay.read_bytes()).hexdigest() != REFERENCE:
        raise ValueError("Exact physical v489 replay failed")
    coverage = json.loads(replay.read_bytes())["coverage"]
    centers = [row["centerXY"] for row in coverage if row["status"] == "diagnostic-counts"]
    if len(centers) != 25 or any(len(rows) != len(centers) for rows in collected.values()):
        raise ValueError("Common tile coverage changed")
    report = {"schema": "BKL046_GO9433_PHYSICAL_RESAMPLING_CONTRASTS_V1",
              "protocolSha256": PLAN, "exactReplaySha256": REFERENCE, "tileCentersXY": centers,
              "modes": {mode: summarize(rows, measurement["mad"], measurement["np"]) for mode, rows in collected.items()},
              "scientificClosures": 0, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
