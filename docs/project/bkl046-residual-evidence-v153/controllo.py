"""Check that the mask reacts to a shared localized positive residual."""
import json
from pathlib import Path
import sys


def main():
    root, deps, out = map(Path, sys.argv[1:])
    sys.path[:0] = [str(root), str(deps)]
    import numpy as np
    from misura import mask_from_auxiliary

    x, y = np.meshgrid(np.arange(16), np.arange(12))
    x, y = x.ravel(), y.ravel()
    xy = np.column_stack((x, y))
    adjacent = np.max(abs(xy[:, None] - xy[None]), axis=-1) <= 1
    index, = np.where((x == 8) & (y == 6))[0]
    design = np.column_stack((np.ones(len(x)), x / 16, y / 12))
    background = np.where((x + y) % 2, .25, -.25)
    supported = background.copy()
    supported[index] += 5.
    common = mask_from_auxiliary(np, design, [supported, supported], adjacent, 3.)
    unilateral = mask_from_auxiliary(np, design, [background, supported], adjacent, 3.)
    negative = mask_from_auxiliary(np, design, [background, background], adjacent, 3.)
    assert np.array_equal(~common, adjacent[:, index]) and common.sum() == 183
    assert unilateral.all() and negative.all()
    outcome = dict(schema="BKL046_AUXILIARY_MASK_RESPONSE_FIXTURE_V1",
                   matchingResidualExcluded=9, singleResidualExcluded=0,
                   nullExcluded=0, synthetic=True)
    with out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(outcome, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
