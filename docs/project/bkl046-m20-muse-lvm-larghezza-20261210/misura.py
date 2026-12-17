"""Compare matched spectral sampling and observed H-alpha widths on v496 apertures."""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "6086ff659ebdecf06568b8e6301b8395fae6a935fee16ba70710bc0215c8121f"
SOURCE = "a50e66653a17b97089735dbbd70520436634b8090553f036dd8fc3b9be46b377"
REFERENCE = "4351870d832cf56f87ede242f956e3262344c037d0c1f25562ce6b5ab8211680"
STEP = .25


def width(np, grid, flux):
    side = (abs(grid) >= 5.5) & (abs(grid) <= 7)
    if min(np.count_nonzero(side & (grid < 0)), np.count_nonzero(side & (grid > 0))) < 4:
        raise ValueError("Insufficient continuum samples for H-alpha width")
    coeff = np.polynomial.polynomial.polyfit(grid[side], flux[side], 1)
    line = abs(grid) <= 4.5
    excess = np.maximum(flux[line] - np.polynomial.polynomial.polyval(grid[line], coeff), 0)
    if not excess.sum() > 0:
        raise ValueError("No positive H-alpha moment")
    center = np.average(grid[line], weights=excess)
    return float(np.sqrt(np.average((grid[line] - center) ** 2, weights=excess)))


def common(np, first, second):
    sample_data = [(row["wave"] - row["center"], row) for row in (first, second)]
    lower = max(wave[0] for wave, _ in sample_data)
    upper = min(wave[-1] for wave, _ in sample_data)
    if lower >= upper:
        raise ValueError("Empty common wavelength range")
    grid = STEP * np.arange(np.ceil(lower / STEP), np.floor(upper / STEP) + 1)
    for wave, _ in sample_data:
        if np.any(np.diff(wave)[(wave[:-1] < grid[-1]) & (wave[1:] > grid[0])] > 1.6):
            raise ValueError("Common grid crosses a missing spectral channel")
    return grid, [{**row, "flux": np.interp(grid, wave, row["flux"]),
                   "variance": np.interp(grid, wave, row["variance"])}
                  for wave, row in sample_data]


def integrate_all(grid, row):
    args = (grid, row["flux"], row["variance"], row["lines"])
    integrate = row["integrate"]
    return {"nominal": integrate(*args, 1, 6.5, 4.5, 0, False),
            "trials": [integrate(*args, degree, 6.5, span, offset, False)
                       for degree, span, offset in product((1, 2), (3.75, 4.5, 5.), (-.5, 0., .5))]}


def harmonize(np, compare, first, second):
    grid, rows = common(np, first, second)
    before = [width(np, grid, row["flux"]) for row in rows]
    target = max(before)
    additional = [float(np.sqrt(max(0, target**2 - value**2))) for value in before]
    radii = [int(np.ceil(4 * sigma / STEP)) for sigma in additional]
    edge = max(radii)
    keep = slice(edge, -edge if edge else None)
    broadened = []
    for row, sigma, radius in zip(rows, additional, radii, strict=True):
        if radius == 0:
            broadened.append(row)
            continue
        x = STEP * np.arange(-radius, radius + 1)
        kernel = np.exp(-.5 * (x / sigma) ** 2)
        kernel /= kernel.sum()
        if len(kernel) >= len(grid):
            raise ValueError("Kernel wider than shared spectrum")
        broadened.append({**row, "flux": np.convolve(row["flux"], kernel, mode="same")})
    trimmed = grid[keep]
    if trimmed.size < 10:
        raise ValueError("Insufficient shared interval after convolution")
    after = [width(np, trimmed, row["flux"][keep]) for row in broadened]
    outcome = {"commonSamples": int(trimmed.size),
               "commonRangeAngstromRelativeToHalpha": [float(trimmed[0]), float(trimmed[-1])],
               "observedSigmaBeforeAngstrom": before, "observedSigmaAfterAngstrom": after,
               "addedKernelSigmaAngstrom": additional,
               "sameGrid": compare(*(integrate_all(
                   trimmed, {**row, "flux": row["flux"][keep], "variance": row["variance"][keep]})
                   for row in rows))}
    if abs(after[0] - after[1]) > .10:
        return dict(outcome, status="width-mismatch")
    outcome["harmonized"] = compare(*(integrate_all(
        trimmed, {**row, "flux": row["flux"][keep], "variance": row["variance"][keep]})
        for row in broadened))
    return dict(outcome, status="width-matched")


def main():
    if sha256((ROOT / "PROTOCOLLO.md").read_bytes()).hexdigest() != PLAN:
        raise ValueError("Frozen harmonization protocol changed")
    source = ROOT.parent / "BKL046-M20-MUSE-LVM-Doppietto-20261210/misura.py"
    code = source.read_bytes()
    if sha256(code).hexdigest() != SOURCE:
        raise ValueError("Frozen v496 source changed")
    source_text = code.decode()
    target_call = '        collected.append({"nominal": baseline_result, "trials": trials})'
    function = "def compare(muse, lvm):"
    if any(source_text.count(text) != 1 for text in (function, target_call)):
        raise ValueError("v496 hook missing")
    augmented = ('        collected.append({"nominal": baseline_result, "trials": trials, '
                 '"wave": wave, "flux": flux, "variance": variance, "integrate": integrate, '
                 '"center": baseline_result["centroidHalphaAngstrom"], '
                 '"lines": lines - lines[1]})')
    collected = []

    def compare(first, second):
        import numpy as np

        original = scope["original_compare"]
        baseline = original(first, second)
        try:
            result = harmonize(np, original, first, second)
        except ValueError as error:
            result = {"status": "spectral-support-refused", "reason": str(error)}
        collected.append(result)
        return baseline

    root, runtime, output = sys.argv[1:]
    output = Path(output)
    replay = output.with_name(output.stem + "-v496.json")
    sys.argv = [str(source), root, runtime, str(replay)]
    scope = {"__file__": str(source), "__name__": "__main__", "compare": compare}
    hooked = source_text.replace(function, "def original_compare(muse, lvm):").replace(target_call, augmented)
    exec(compile(hooked, str(source), "exec"), scope)
    raw = replay.read_bytes()
    if sha256(raw).hexdigest() != REFERENCE:
        raise ValueError("Exact v496 replay failed")
    pairs = json.loads(raw)["apertures"]
    apertures = [{**pair, "resolutionCheck": test} for pair, test in zip(pairs, collected, strict=True)]
    report = {"schema": "BKL046_M20_MUSE_LVM_SPECTRAL_WIDTH_V1",
              "protocolSha256": PLAN, "exactReplaySha256": REFERENCE, "apertures": apertures,
              "scientificClosures": 0, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
