"""Compare held-out constant and planar backgrounds on the v489 physical inputs."""

from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "3c8c7ff8b82a6aa22bd677a742f1ebae35bcc812460328e6c2f56775f3b4db4b"
SOURCE = "82ac956fd226f91d22486fd5a4324fcab8579c5de1321d0e001338dead6523de"
REFERENCE = "1420b4298ae73e071b0f241cf506187955a7a57418025c1a5c7d87a703ce946f"


def background(noise, first, second, keep, mode):
    np, side = noise["np"], noise["SIDE"]
    y, x = np.indices((side, side)).reshape(2, -1) - (side - 1) / 2
    design = np.column_stack((np.ones(len(x)), x, y))
    a, b = first[mode], second[mode]
    weights = (a * first[3], b * second[3])
    residual = np.sum(a * first[2], axis=1) - np.sum(b * second[2], axis=1)

    def blocks(size):
        for top in range(0, side, size):
            for left in range(0, side, size):
                group = (top // 8 + left // 8) % 2
                ids = ((top + np.arange(size))[:, None] * side + left + np.arange(size)).ravel()
                yield group, ids

    result = {"samples": {4: [], 8: []}, "folds": []}
    for training_group in (0, 1):
        training_ids = [ids[keep[ids]] for group, ids in blocks(8)
                        if group == training_group and keep[ids].sum() >= 32]
        fold = {"trainGroup": training_group, "trainBlocks": len(training_ids), "qualified": False}
        result["folds"].append(fold)
        if len(training_ids) < 8:
            continue
        training_design = np.array([np.median(design[ids], axis=0) for ids in training_ids])
        medians = np.array([np.median(residual[ids]) for ids in training_ids])
        plane, _, rank, _ = np.linalg.lstsq(training_design, medians, rcond=None)
        if rank != 3:
            continue
        error_constant = residual - np.mean(medians)
        error_plane = residual - design @ plane
        fold.update(qualified=True, slopesElectronPerPixel=plane[1:].tolist())
        for size in (4, 8):
            for group, ids in blocks(size):
                if group == training_group or not keep[ids].all():
                    continue
                sigma = np.hypot(*(noise["aperture_sigma"](frame[1][ids].ravel(), weight[ids].ravel())
                                   for frame, weight in zip((first, second), weights)))
                result["samples"][size].append([float(error_constant[ids].sum() / sigma),
                                                float(error_plane[ids].sum() / sigma)])
    return result


def summarize(results, mad):
    def statistics(pairs):
        summary = {"completeBlocks": len(pairs)}
        if pairs:
            constant, plane = zip(*pairs)
            summary.update(constantMad=mad(constant), planeMad=mad(plane))
        return summary

    return {f"{size}x{size}": {
        "pooled": statistics([pair for result in results for pair in result["samples"][size]]),
        "byTile": [dict(statistics(result["samples"][size]), folds=result["folds"]) for result in results],
    } for size in (4, 8)}


def main():
    if sha256((ROOT / "PROTOCOLLO.md").read_bytes()).hexdigest() != PLAN:
        raise ValueError("Frozen background protocol changed")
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
        measurement.update(mad=noise["mad"], array=noise["np"].array)

        def both(first, second, keep, mode):
            baseline = original(first, second, keep, mode)
            name = ("nearest", "bilinear")[mode - 4]
            collected[name].append(background(noise, first, second, keep, mode))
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
    def mad(values):
        return measurement["mad"](measurement["array"](values))

    report = {"schema": "BKL046_GO9433_PHYSICAL_RESAMPLING_BACKGROUND_V1",
              "protocolSha256": PLAN, "exactReplaySha256": REFERENCE, "tileCentersXY": centers,
              "modes": {mode: summarize(rows, mad) for mode, rows in collected.items()},
              "scientificClosures": 0, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
