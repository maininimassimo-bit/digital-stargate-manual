"""Distinguish coarse-grid, detector-chip and visit-overlap exclusions."""
import json
from pathlib import Path
import runpy
import sys
import warnings

CODE = "7ab82c8bca62c5db1e183aaceb33d84e2991494a4c6ad44bf7476b84f8af9c5f"


def diagnose(root, weight_code, deps):
    sys.path.insert(0, str(deps))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    from hashlib import sha256
    from itertools import combinations
    warnings.filterwarnings("ignore", category=FITSFixedWarning)

    source = Path(__file__).with_name("fasi-lmc.py")
    if sha256(source.read_bytes()).hexdigest() != CODE:
        raise ValueError("Phase code pin mismatch")
    ops = runpy.run_path(str(source))
    captures = ops["frames"](root, fits)
    ids = [row[2] for row in captures]
    ratio = runpy.run_path(str(ops["verified"](weight_code, ops["WEIGHT_CODE"])))["ratio"]
    if not ops["controls"](np, ratio):
        raise ValueError("Analytic controls")
    banks = []
    for chip in (1, 2):
        data = ops["chip_data"](fits, WCS, captures[0][3], chip)
        base, dq, _ = data
        x = np.rint(np.linspace(.01, .99, 81) * (dq.shape[1] - 1)).astype(int)
        y = np.rint(np.linspace(.01, .99, 41) * (dq.shape[0] - 1)).astype(int)
        xx, yy = np.meshgrid(x, y)
        grid = np.column_stack((xx.ravel(), yy.ravel()))
        world = base.pixel_to_world_values(*grid.T)
        del data, dq
        banks.append((base, grid, world))
    matrices = [[], []]
    for _, _, _, path in captures:
        for detector in (1, 2):
            data = ops["chip_data"](fits, WCS, path, detector)
            for i, (base, grid, world) in enumerate(banks):
                matrices[i].append(ops["projection"](np, base, world, grid, data))
    results = []
    for i, rows in enumerate(matrices):
        seen, clear, valid, phase, sigma = (np.stack(series, axis=1) for series in zip(*rows, strict=True))
        seen = seen.reshape(-1, 5, 2)
        clear = clear.reshape(-1, 5, 2)
        valid = valid.reshape(-1, 5, 2)
        unique = seen.sum(axis=2) == 1
        chosen = seen.argmax(axis=2)
        phase = np.take_along_axis(phase.reshape(-1, 5, 2, 2), chosen[..., None, None], axis=2).squeeze(2)
        sigma = np.take_along_axis(sigma.reshape(-1, 5, 2), chosen[..., None], axis=2).squeeze(2)
        clean = unique & clear.any(axis=2)
        eligible = unique & valid.any(axis=2)
        shared = eligible.all(axis=1)
        cases = []
        for members in (*combinations(range(5), 4), tuple(range(5))):
            mask = eligible[:, members].all(axis=1)
            cases.append(dict(frames=[ids[k] for k in members],
                sameChipInBounds=int(seen[:, members, i].all(axis=1).sum()),
                uniqueChipInBounds=int(unique[:, members].all(axis=1).sum()),
                ambiguousChip=int((seen[:, members].sum(axis=2) > 1).any(axis=1).sum()),
                cleanDq=int(clean[:, members].all(axis=1).sum()),
                ownSupport=ops["compare"](np, ratio, phase[mask][:, members], sigma[mask][:, members]),
                sharedSupport=ops["compare"](np, ratio, phase[shared][:, members], sigma[shared][:, members])))
        results.append(dict(referenceChip=i+1,cases=cases))
    return dict(schema="BKL046_WFC3_LMC_DENSE_CROSS_CHIP_SUPPORT_V1", results=results, gridPerChip=[81, 41],
                visitGeometryOnly=True, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(diagnose(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
