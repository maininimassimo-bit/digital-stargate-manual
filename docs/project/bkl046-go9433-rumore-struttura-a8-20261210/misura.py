"""Stratify the v489 4x4 residuals by structure in the independent A8 exposure."""

from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "b19a8a0aa64cb42a279f24c2b5e23c7af3c1852ef5bc3e88e1cca9d01803acc3"
SOURCE = "82ac956fd226f91d22486fd5a4324fcab8579c5de1321d0e001338dead6523de"
REFERENCE = "1420b4298ae73e071b0f241cf506187955a7a57418025c1a5c7d87a703ce946f"


def classify(np, reference, flags, keep, baseline):
    side, _ = reference.shape
    valid = (flags == 0) & np.isfinite(reference)
    sky = np.median(reference[valid])
    signals, gradients = [], []
    for top in range(0, side, 4):
        for left in range(0, side, 4):
            ids = ((top + np.arange(4))[:, None] * side + left + np.arange(4)).ravel()
            if not keep[ids].all():
                continue
            block = reference[top:top + 4, left:left + 4]
            signals.append(float(np.maximum(block - sky, 0).mean()))
            gradients.append(float(np.sqrt(np.mean(np.concatenate(
                (np.diff(block, axis=0).ravel(), np.diff(block, axis=1).ravel())) ** 2))))
    if len(signals) != len(baseline["blocks"]):
        raise ValueError("Block alignment with v489 changed")
    response = np.array(baseline["blocks"])[:, 1:] if signals else np.empty((0, 2))
    count = len(response) // 4
    result = {}
    for name, values in (("positiveA8Signal", signals), ("a8GradientRms", gradients)):
        if count < 8:
            result[name] = {"completeBlocks": len(response), "qualified": False}
            continue
        scores = np.asarray(values)
        order = np.argsort(scores, kind="stable")
        low, high = order[:count], order[-count:]
        result[name] = {"completeBlocks": len(response), "qualified": True,
                        "low": np.column_stack((scores[low], response[low])),
                        "high": np.column_stack((scores[high], response[high]))}
    return result


def summarize(np, mad, tiles):
    def statistics(rows):
        return {"blocks": len(rows), "normalizedMad": mad(rows[:, 1]),
                "medianExpectedFactor": float(np.median(rows[:, 2])),
                "scoreRange": [float(rows[:, 0].min()), float(rows[:, 0].max())]}

    report = {}
    for indicator in ("positiveA8Signal", "a8GradientRms"):
        groups = [tile[indicator] for tile in tiles]
        included = [group for group in groups if group["qualified"]]
        if not included:
            raise ValueError("No regions qualify for the comparison")
        pooled = {band: statistics(np.concatenate([group[band] for group in included]))
                  for band in ("low", "high")}
        by_tile = [{"qualified": group["qualified"], "completeBlocks": group["completeBlocks"],
                    **{band: statistics(group[band]) for band in ("low", "high") if group["qualified"]}}
                   for group in groups]
        report[indicator] = {"regionsQualified": len(included), "pooled": pooled, "byTile": by_tile,
                             "regionsHigherInHighClass": sum(
                                 row["high"]["normalizedMad"] > row["low"]["normalizedMad"]
                                 for row in by_tile if row["qualified"])}
    return report


def main():
    if sha256((ROOT / "PROTOCOLLO.md").read_bytes()).hexdigest() != PLAN:
        raise ValueError("Frozen structure protocol changed")
    source = ROOT.parent / "BKL046-GO9433-Rumore-340s-20261210/misura.py"
    code = source.read_bytes()
    if sha256(code).hexdigest() != SOURCE:
        raise ValueError("Frozen v489 source changed")
    source_text = code.decode()
    target = '        shifts = [api["np"].array(row["translationXY"]) for row in registrations]'
    if source_text.count(target) != 1:
        raise ValueError("v489 hook missing")
    hook = '        measure = wrap(namespace, measure)\n'
    collected = {"nearest": [], "bilinear": []}
    measurement = {}

    def wrap(noise, measure):
        np, side = noise["np"], noise["SIDE"]
        measurement.update(np=np, mad=noise["mad"])

        def capture(ref, frames, shifts, pam, center):
            x, y = center
            half = side // 2
            roi = np.s_[y - half:y + half, x - half:x + half]
            original = noise["read_mode"]

            def read_mode(first, second, keep, mode):
                baseline = original(first, second, keep, mode)
                name = ("nearest", "bilinear")[mode - 4]
                collected[name].append(classify(np, ref[0][roi], ref[1][roi], keep, baseline))
                return baseline

            noise["read_mode"] = read_mode
            try:
                return measure(ref, frames, shifts, pam, center)
            finally:
                noise["read_mode"] = original

        return capture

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
    report = {"schema": "BKL046_GO9433_PHYSICAL_RESAMPLING_A8_STRUCTURE_V1",
              "protocolSha256": PLAN, "exactReplaySha256": REFERENCE, "tileCentersXY": centers,
              "modes": {mode: summarize(measurement["np"], measurement["mad"], rows)
                        for mode, rows in collected.items()},
              "scientificClosures": 0, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
