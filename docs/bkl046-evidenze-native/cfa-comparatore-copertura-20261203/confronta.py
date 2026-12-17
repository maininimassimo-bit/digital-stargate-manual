import argparse
import hashlib
import itertools
import json
from pathlib import Path
import sys
import tempfile


CHANNELS = "RGB"
PATTERNS = ("RGGB", "GRBG", "GBRG", "BGGR")
ARMS = ("distinct", "repeated", "weighted", "matching", "nonmatching")
VALUES = (13/128, 31/128, 71/128)
RTOL = 1e-6


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_oracle(path):
    raw = path.read_bytes()
    if sha(raw) != "54be15a44a89e0e7cff66a3592af52ada0ef84fb36c6adeaa661ba160d8b6bda":
        raise ValueError("Frozen analytic oracle changed")
    namespace = {"__name__": "frozen_cfa_oracle"}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace


def expected_rows(np, oracle, pattern, arm):
    offsets = oracle["OFFSETS"]
    weighted = arm in ("weighted", "matching", "nonmatching")
    weights = tuple(range(1,17)) if weighted else (1,)*16
    if arm == "repeated":
        offsets = (offsets[0],)*16
    omitted = (0,3,3) if arm == "matching" else None
    samples, _ = oracle["integrate"](pattern, offsets, weights, omitted)
    return np.array([[[samples[x,y][c] for x in range(6,14)] for y in range(6,14)]
                     for c in CHANNELS], dtype=float)


def load_fits(np, fits, path):
    raw = path.read_bytes()
    import io
    with fits.open(io.BytesIO(raw), memmap=False) as hdus:
        hdus.verify("exception")
        if len(hdus) != 1 or hdus[0].data.shape != (3,32,32) or hdus[0].header["BITPIX"] not in (-32,-64):
            raise ValueError(f"Expected single linear floating RGB image: {path.name}")
        samples = np.asarray(hdus[0].data, dtype=float)
        if not np.isfinite(samples).all():
            raise ValueError(f"Nonfinite samples: {path.name}")
        return samples[:,6:14,6:14], sha(raw)


def assess(np, fits, oracle, folder):
    rows = []
    for pattern, arm in itertools.product(PATTERNS, ARMS):
        destination = folder / pattern / arm
        expected = expected_rows(np, oracle, pattern, arm)
        image, image_pin = load_fits(np, fits, destination / "rgb.fits")
        weights, weight_pin = load_fits(np, fits, destination / "weights.fits")
        if np.any(weights < 0):
            raise ValueError(f"Negative weight: {pattern}/{arm}")
        support = expected > 0
        reference_image = np.broadcast_to(np.array(VALUES)[:,None,None], expected.shape)
        positive = weights > 0
        mismatches = int(np.count_nonzero(support != positive))
        intensity_residual = float(np.max(np.abs(image[support] - reference_image[support])))
        scale = float(np.median(weights[support]/expected[support]))
        fitted_good = scale > 0 and bool(np.allclose(weights[support], scale*expected[support], rtol=RTOL, atol=0))
        absolute_good = bool(np.allclose(weights[support], expected[support], rtol=RTOL, atol=0))
        rows.append(dict(
            pattern=pattern, arm=arm, imageSha256=image_pin, weightsSha256=weight_pin,
            supportMismatches=mismatches, intensityMaxAbsResidual=intensity_residual,
            rawWeightScaleComparedToOracle=scale, relativeWeightShapeMatches=fitted_good,
            absoluteWeightsMatch=absolute_good,
            candidateMatch=mismatches==0 and intensity_residual<=RTOL and absolute_good,
        ))
    return rows


def self_test(np, fits, oracle):
    def write(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        fits.PrimaryHDU(np.asarray(data, dtype=np.float32)).writeto(path, overwrite=True)

    def products(folder):
        for pattern, arm in itertools.product(PATTERNS, ARMS):
            weight = np.zeros((3,32,32))
            weight[:,6:14,6:14] = expected_rows(np, oracle, pattern, arm)
            image = np.where(weight>0, np.array(VALUES)[:,None,None], 0.)
            path = folder / pattern / arm
            write(path/"rgb.fits", image)
            write(path/"weights.fits", weight)

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        products(folder)
        if not all(row["candidateMatch"] for row in assess(np, fits, oracle, folder)):
            raise ValueError("Reference simulation failed")
        target = folder/"RGGB"/"weighted"/"weights.fits"
        unaltered = fits.getdata(target, memmap=False)
        write(target, unaltered * .25)
        altered = next(r for r in assess(np, fits, oracle, folder) if r["pattern"]=="RGGB" and r["arm"]=="weighted")
        if not altered["relativeWeightShapeMatches"] or altered["candidateMatch"]:
            raise ValueError("Rescaled weights incorrectly pass the absolute gate")
        changed = unaltered.copy()
        changed[0,7,7] = 0
        write(target, changed)
        if all(r["candidateMatch"] for r in assess(np, fits, oracle, folder)):
            raise ValueError("Lost coverage went undetected")
        write(target, unaltered)
        image_path = target.with_name("rgb.fits")
        image = fits.getdata(image_path, memmap=False)
        image[0,7,7] += .01
        write(image_path, image)
        if all(r["candidateMatch"] for r in assess(np, fits, oracle, folder)):
            raise ValueError("Altered intensity went undetected")
    return dict(cases=20, controls=["exact", "rescaled", "lost-coverage", "altered-intensity"], nativeExecutions=0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runtime", type=Path)
    parser.add_argument("oracle", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--products", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.runtime))
    import numpy as np
    from astropy.io import fits
    oracle = read_oracle(args.oracle)
    if args.products is None:
        result = self_test(np, fits, oracle)
    else:
        rows = assess(np, fits, oracle, args.products)
        result = dict(rows=rows, allCandidateMatches=all(row["candidateMatch"] for row in rows))
    result.update(schema="BKL046_CFA_SQUARE_DROP_EXPORT_ASSESSMENT_V1",
                  authenticationPerformed=False, scientificConclusion=False)
    with args.report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
