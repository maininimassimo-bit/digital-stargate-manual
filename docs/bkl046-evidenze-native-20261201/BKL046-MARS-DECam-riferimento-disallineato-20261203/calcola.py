from hashlib import file_digest
import json
from pathlib import Path
import sys


EXPECTED_FITS = "bc354fee58fc6a7841f01ef3cba34c4452d41678d3262acdf47e856e923548d1"


def main():
    source, packages = map(Path, sys.argv[1:])
    with source.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != EXPECTED_FITS:
            raise ValueError("Frozen FITS hash mismatch")
    sys.path.insert(0, str(packages))
    from astropy.io import fits
    import numpy as np

    with fits.open(source, memmap=True) as hdus:
        if len(hdus) != 1 or hdus[0].verify_checksum() != 1 or hdus[0].verify_datasum() != 1:
            raise ValueError("Invalid FITS checksums")
        image = hdus[0].data
        if image.shape != (4094, 2046) or not np.isfinite(image).all():
            raise ValueError("Unexpected geometry or samples")
        result = evaluate(np, image)
    print(json.dumps(result, indent=2, allow_nan=False))


def evaluate(np, image):
    height, width = image.shape
    yy, xx = np.mgrid[8:height-8:8, 8:width-8:8]
    yy, xx = yy.ravel(), xx.ravel()
    clean = image[yy, xx].astype(np.float64)
    x = xx / (width - 1) - 0.5
    y = yy / (height - 1) - 0.5
    plane = np.column_stack((np.ones(x.size), x, y))
    additive = plane @ np.array([75.0, 1300.0, -850.0])
    gain = plane @ np.array([0.0, 0.10, -0.08])
    observed = clean * (1 + gain) + additive
    fit_tiles = ((xx // 128 + yy // 128) % 2) == 0
    check = ~fit_tiles
    low, high = np.quantile(clean[fit_tiles], [0.25, 0.75])
    center_fit = fit_tiles & (clean >= low) & (clean <= high)
    scale = np.std(clean[fit_tiles])

    def rms(values):
        return float(np.sqrt(np.mean(values * values)))

    def rounded(value):
        return round(float(value), 9)

    rows = []
    for dx in (0.0, 0.1, 0.25, 0.5):
        reference = (1 - dx) * clean + dx * image[yy, xx + 1].astype(np.float64)
        joint = np.column_stack((plane, plane * (reference / scale)[:, None]))
        for name, mask in (("all", fit_tiles), ("central50", center_fit)):
            for mode in ("additive", "joint"):
                design = plane if mode == "additive" else joint
                coefficients, _, rank, singular = np.linalg.lstsq(
                    design[mask], (observed - reference)[mask], rcond=None
                )
                if rank != design.shape[1]:
                    raise ValueError("Fit is rank deficient")
                a = plane @ coefficients[:3]
                m = np.zeros_like(clean) if mode == "additive" else plane @ coefficients[3:] / scale
                corrected = (observed - a) / (1 + m)
                probe_errors = {}
                for label, x0, y0, sigma in (("compact", 511, 1024, 4), ("diffuse", 1400, 3070, 192)):
                    py, px = np.mgrid[y0-3*sigma:y0+3*sigma+1, x0-3*sigma:x0+3*sigma+1]
                    profile = np.exp(-((px-x0)**2 + (py-y0)**2) / (2*sigma**2))
                    local_x, local_y = px / (width-1) - .5, py / (height-1) - .5
                    true_m = .10 * local_x - .08 * local_y
                    fit_m = 0 if mode == "additive" else (
                        coefficients[3] + coefficients[4] * local_x + coefficients[5] * local_y
                    ) / scale
                    probe_errors[label] = rounded(
                        100 * (np.sum(profile * (1 + true_m) / (1 + fit_m)) / np.sum(profile) - 1)
                    )
                rows.append(dict(shiftX=dx, fitIntensity=name, model=mode,
                                 trainingSamples=int(mask.sum()), condition=rounded(singular[0] / singular[-1]),
                                 additiveRMSE=rounded(rms((a-additive)[check])),
                                 multiplicativeRMSE=rounded(rms(((m-gain)*clean)[check])),
                                 correctedImageRMSE=rounded(rms((corrected-clean)[check])),
                                 fixedModelProbeFluxErrorPercent=probe_errors))
    oracle = rows[1]
    if oracle["correctedImageRMSE"] > 1e-7 or oracle["multiplicativeRMSE"] > 1e-7:
        raise ValueError("Aligned joint oracle failed")
    return dict(schema="BKL046_DECAM_MGC_REGISTERED_REFERENCE_SENSITIVITY_V1",
                axis="DIFFUSE_BACKGROUND/2", fitsSha256=EXPECTED_FITS,
                validationSamples=int(check.sum()), results=rows,
                nativeInvocations=0, scientificClosures=0)


if __name__ == "__main__":
    main()
