"""Compare matched FLT and FLC noise on the physical v489 exposures."""

from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "97396cc850a9a6c9d2ccc4f14d15a15d075658429f370bf4eb7c8bf93a934c17"
SOURCE = "82ac956fd226f91d22486fd5a4324fcab8579c5de1321d0e001338dead6523de"
REFERENCE = "1420b4298ae73e071b0f241cf506187955a7a57418025c1a5c7d87a703ce946f"
FLC = {"j6mf01b1q": "8bfd337133f6accd932ef97e3d46e9cc7ea455f6e8052567aeeffd98d1619dfc",
       "j6mf95l4q": "2e5fbc11d68319d4fa8dd6a6ced985332aebef1576b5be07ec9535635bb0b7ce"}


def paired(noise, flt, flc, keep, mode):
    np, side = noise["np"], noise["SIDE"]
    keep = keep & flc[0][0] & flc[1][0]
    result = {"commonPixels": int(keep.sum()), "blocks": {}}
    pairs = (flt, flc)
    weights = [[flt[i][mode] * pair[i][3] for i in range(2)] for pair in pairs]
    residuals = [np.sum(flt[0][mode] * pair[0][2], axis=1) -
                 np.sum(flt[1][mode] * pair[1][2], axis=1) for pair in pairs]
    if keep.any():
        residuals = [values - np.median(values[keep]) for values in residuals]
    for size in (4, 8):
        y, x = np.indices((size, size))
        groups = {"sum": [], "checkerboard": []}
        for top in range(0, side, size):
            for left in range(0, side, size):
                ids = ((top + y) * side + left + x).ravel()
                if not keep[ids].all():
                    continue
                patterns = (("sum", np.ones(ids.size)), ("checkerboard", (-1) ** (y + x).ravel()))
                for name, sign in patterns:
                    numer = [float((values[ids] * sign).sum()) for values in residuals]
                    sigmas = [np.hypot(*(noise["aperture_sigma"](
                        flt[i][1][ids].ravel(), (weight[i][ids] * sign[:, None]).ravel())
                        for i in range(2))) for weight in weights]
                    if min(sigmas) <= 0:
                        raise ValueError("Degenerate signed variance")
                    groups[name].append([numer[0] / sigmas[0], numer[1] / sigmas[1],
                                         (numer[1] - numer[0]) / sigmas[0], sigmas[1] / sigmas[0]])
        result["blocks"][f"{size}x{size}"] = groups
    return result


def summary(noise, rows):
    np, mad = noise["np"], noise["mad"]

    def statistics(values):
        if not values:
            return {"completeBlocks": 0}
        array = np.asarray(values)
        return {"completeBlocks": len(array), "fltMad": mad(array[:, 0]), "flcMad": mad(array[:, 1]),
                "productDifferenceMadInFltSigma": mad(array[:, 2]),
                "medianPredictedSigmaRatio": float(np.median(array[:, 3]))}

    return {shape: {name: {
        "pooled": statistics([item for row in rows for item in row["blocks"][shape][name]]),
        "byTile": [dict(statistics(row["blocks"][shape][name]), commonPixels=row["commonPixels"])
                   for row in rows],
    } for name in ("sum", "checkerboard")} for shape in ("4x4", "8x8")}


def main():
    if sha256((ROOT / "PROTOCOLLO.md").read_bytes()).hexdigest() != PLAN:
        raise ValueError("Frozen CTE protocol changed")
    source = ROOT.parent / "BKL046-GO9433-Rumore-340s-20261210/misura.py"
    code = source.read_bytes()
    if sha256(code).hexdigest() != SOURCE:
        raise ValueError("Frozen v489 source changed")
    source_text = code.decode()
    target = '        shifts = [api["np"].array(row["translationXY"]) for row in registrations]'
    if source_text.count(target) != 1:
        raise ValueError("v489 hook missing")
    hook = '        measure = wrap(namespace, measure, image, frames, api["fits"], base)\n'
    archive, raw_a8, runtime, scipy, flc_root, output = sys.argv[1:]
    output = Path(output)
    replay = output.with_name(output.stem + "-v489.json")
    collected = {"nearest": [], "bilinear": []}
    diagnostics = {"maximumWeightDifference": 0.0, "mapsCompared": 0}
    helpers = {}

    def wrap(noise, measure, image, flt_frames, fits, base):
        helpers.update(noise)
        flc_frames = {}
        for root, frames in zip(FLC, flt_frames):
            correct = Path(flc_root) / f"{root}_flc.fits"
            original = base / f"{root}_flt.fits"
            flc = image(correct, FLC[root], 340.0, root)
            a, b = fits.getheader(original), fits.getheader(correct)
            if (a["CCDGAIN"] != 2 or b["CCDGAIN"] != 2 or a["PCTECORR"] == "COMPLETE" or
                    b["PCTECORR"] != "COMPLETE" or any(
                        fits.getheader(file, "SCI", slot)["BUNIT"].strip().upper() != "ELECTRONS"
                        for file in (original, correct) for slot in (1, 2))):
                raise ValueError("Unexpected pair calibration")
            flc_frames[id(frames)] = flc
        original_read = noise["read_mode"]
        original_sampling = noise["sampling"]

        def capture(ref, frames, shifts, pam, center):
            samples = {}

            def sample(frame, world, pams):
                original = original_sampling(frame, world, pams)
                corrected = original_sampling(flc_frames[id(frame)], world, pams)
                if original is None:
                    return original
                np = noise["np"]
                if corrected is None or not np.array_equal(original[1], corrected[1]):
                    raise ValueError("FLC detector mapping differs")
                delta = max(float(np.max(np.abs(original[k] - corrected[k]))) for k in (4, 5))
                if delta >= .00001:
                    raise ValueError("FLC interpolation weights differ")
                diagnostics["maximumWeightDifference"] = max(diagnostics["maximumWeightDifference"], delta)
                diagnostics["mapsCompared"] += 1
                samples[id(original)] = corrected
                return original

            def read_mode(first, second, keep, mode):
                baseline = original_read(first, second, keep, mode)
                name = ("nearest", "bilinear")[mode - 4]
                collected[name].append(paired(
                    noise, (first, second), (samples[id(first)], samples[id(second)]), keep, mode))
                return baseline

            noise.update(sampling=sample, read_mode=read_mode)
            try:
                return measure(ref, frames, shifts, pam, center)
            finally:
                noise.update(sampling=original_sampling, read_mode=original_read)

        return capture

    sys.argv = [str(source), archive, raw_a8, runtime, scipy, str(replay), "--wide"]
    scope = {"__file__": str(source), "__name__": "__main__", "wrap": wrap}
    exec(compile(source_text.replace(target, hook + target), str(source), "exec"), scope)
    if sha256(replay.read_bytes()).hexdigest() != REFERENCE:
        raise ValueError("Exact physical v489 replay failed")
    coverage = json.loads(replay.read_bytes())["coverage"]
    centers = [row["centerXY"] for row in coverage if row["status"] == "diagnostic-counts"]
    if len(centers) != 25 or any(len(rows) != len(centers) for rows in collected.values()):
        raise ValueError("Common tile coverage changed")
    report = {"schema": "BKL046_GO9433_PHYSICAL_RESAMPLING_CTE_V1",
              "protocolSha256": PLAN, "exactReplaySha256": REFERENCE, "tileCentersXY": centers,
              "flcSha256": FLC, "wcsPairCheck": diagnostics,
              "modes": {mode: summary(helpers, rows) for mode, rows in collected.items()},
              "scientificClosures": 0, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
