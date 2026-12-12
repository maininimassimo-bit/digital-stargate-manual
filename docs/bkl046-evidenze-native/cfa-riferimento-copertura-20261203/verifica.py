import itertools
import json
from pathlib import Path
import sys


# Coordinates are quarters of an input pixel. A drop spans two quarter units.
PATTERNS = ("RGGB", "GRBG", "GBRG", "BGGR")
CHANNELS = "RGB"
OFFSETS = tuple(itertools.product((1, 3, 5, 7), repeat=2))
INTERIOR = tuple(itertools.product(range(6, 14), repeat=2))


def integrate(pattern, offsets, frame_weights, omitted=None):
    weights = {cell: dict.fromkeys(CHANNELS, 0) for cell in INTERIOR}
    flux = {cell: dict.fromkeys(CHANNELS, 0) for cell in INTERIOR}
    for frame, ((dx, dy), weight) in enumerate(zip(offsets, frame_weights, strict=True)):
        for y, x in itertools.product(range(9), repeat=2):
            if (frame, x, y) == omitted:
                continue
            center_x, center_y = 4*x + 2 + dx, 4*y + 2 + dy
            left, top = center_x - 1, center_y - 1
            if left % 2 or top % 2:
                raise ValueError("Drop must align with the output-cell edges")
            cell = (left // 2, top // 2)
            if cell not in weights:
                continue
            color = pattern[(y % 2)*2 + x % 2]
            # Three distinguishable constant channel signals.
            signal = {"R": 13, "G": 31, "B": 71}[color]
            weights[cell][color] += weight
            flux[cell][color] += weight * signal
    return weights, flux


def summarize(weights, flux):
    summary = {}
    for color, value in zip(CHANNELS, (13, 31, 71), strict=True):
        support = [row[color] for row in weights.values()]
        for cell, row in weights.items():
            if flux[cell][color] != row[color] * value:
                raise ValueError(f"Flux invariant failed at {cell}, {color}")
        summary[color] = dict(
            covered=sum(weight > 0 for weight in support),
            minWeight=min(support), maxWeight=max(support),
            totalWeight=sum(support),
        )
    return summary


def expected_weights(pattern, cell, weights):
    # Independent inverse mapping from an output cell to its eligible phases.
    i, j = cell
    expected = dict.fromkeys(CHANNELS, 0)
    for k in range(4):
        for l in range(4):
            if (i - 1 - k) % 2 or (j - 1 - l) % 2:
                continue
            parity_x = ((i - 1 - k) // 2) % 2
            parity_y = ((j - 1 - l) // 2) % 2
            expected[pattern[parity_y*2 + parity_x]] += weights[4*k + l]
    return expected


def main():
    directory = Path(sys.argv[1])
    results = {}
    for pattern in PATTERNS:
        unit = (1,) * len(OFFSETS)
        weighted = tuple(range(1, len(OFFSETS) + 1))
        diverse, diverse_flux = integrate(pattern, OFFSETS, unit)
        repeated, repeated_flux = integrate(pattern, (OFFSETS[0],)*len(OFFSETS), unit)
        varying, varying_flux = integrate(pattern, OFFSETS, weighted)
        holes, holes_flux = integrate(pattern, OFFSETS, weighted, omitted=(0, 3, 3))
        if any(row != {"R": 1, "G": 2, "B": 1} for row in diverse.values()):
            raise ValueError("Diverse phase coverage failed")
        if any(row != expected_weights(pattern, cell, weighted) for cell, row in varying.items()):
            raise ValueError("Analytic weighted inverse disagrees")
        changes = [(cell, c, varying[cell][c]-row[c]) for cell, row in holes.items()
                   for c in CHANNELS if row[c] != varying[cell][c]]
        if changes != [((7, 7), pattern[3], 1)]:
            raise ValueError("Omitted detector pixel damaged unexpected support")
        repeated_stats = summarize(repeated, repeated_flux)
        if [repeated_stats[c]["covered"] for c in CHANNELS] != [4, 8, 4]:
            raise ValueError("Repeated phase coverage failed")
        results[pattern] = dict(
            diverse=summarize(diverse, diverse_flux), repeated=repeated_stats,
            varying=summarize(varying, varying_flux), omitted=summarize(holes, holes_flux),
            omittedEffect=changes,
        )
    report = dict(
        schema="BKL046_CFA_SQUARE_DROP_SUPPORT_REFERENCE_V1", scale=2, drop=.5,
        offsetQuarterPixels=OFFSETS, interiorCells=len(INTERIOR), cases=results,
        nativeExecutions=0, scientificClosures=0,
    )
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
