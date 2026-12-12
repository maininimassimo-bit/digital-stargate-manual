import json
from hashlib import sha256
from pathlib import Path
import sys


def read_checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Frozen input changed: {path.name}")
    return data


def main():
    directory, runtime, support, archive = map(Path, sys.argv[1:])
    previous = archive / "BKL046-N11B-ACS-allineamento-visite-20261203"
    loader = previous / "verifica.py"
    source = read_checked(loader, "2d510ad05aaa905f7d8514fcba611fbd9292cc2b8953b082870a31b20684c4ea").decode()
    report = json.loads(read_checked(previous / "riscontro.json", "aec162df9f89bf64df9e9dcc913a999721a7d48d022a98c950a5ce0932f73890"))
    load_images, middle = source.split("    def highpass(image,mask):", 1)
    _, sample_grid = middle.split('    sky,clear=loaded["loaded"]["grids"]["N11B"]', 1)
    sample_grid, _ = sample_grid.split("    rows=[]", 1)
    shift = report["shiftReferencePixels"]
    frozen_run = (
        load_images + f"    shift=np.asarray({shift!r})\n"
        + '    sky,clear=loaded["loaded"]["grids"]["N11B"]' + sample_grid
        + "    return locals()\n"
    )
    namespace = {"__file__": str(loader)}
    args = sys.argv
    try:
        sys.argv = [str(loader), str(directory), str(runtime), str(support), str(archive)]
        exec(compile(frozen_run, str(loader), "exec"), namespace)
        inputs = namespace["main"]()
    finally:
        sys.argv = args

    np = inputs["np"]
    radius, ring, common = (inputs[name] for name in ("rad", "ring", "common"))
    images = inputs["predictions"]
    rx, ry = inputs["rx"], inputs["ry"]
    center = np.argmin(radius)
    east = rx >= rx[center]
    north = ry >= ry[center]
    quadrants = {
        "x+y+": east & north,
        "x-y+": ~east & north,
        "x-y-": ~east & ~north,
        "x+y-": east & ~north,
    }
    masks = {"none": np.zeros_like(common), **quadrants}
    cases = []
    for baseline in report["contrasts"]:
        r = baseline["radius"]
        aperture = radius <= r
        for label, rejected in masks.items():
            inside = aperture & ~rejected
            outside = ring & ~rejected
            on, off = inside & common, outside & common
            coverage = [float(on.sum() / inside.sum()), float(off.sum() / outside.sum())]
            if min(coverage) < .5:
                raise ValueError(f"Insufficient common support at {r} arcsec, {label}")

            def score(v):
                return float(np.mean(v[on]) - np.median(v[off]))

            visit_one = score(images["01", False])
            before = [visit_one, score(images["02", False])]
            after = [visit_one, score(images["02", True])]
            if label == "none":
                np.testing.assert_allclose(before, baseline["bilinearUnshifted"], rtol=1e-10, atol=0)
                np.testing.assert_allclose(after, baseline["bilinearShifted"], rtol=1e-10, atol=0)
            gap_before = abs(before[0] - before[1])
            gap_after = abs(after[0] - after[1])
            cases.append(dict(
                radius=r, excluded=label, coverage=coverage,
                sampleCounts=[int(on.sum()), int(off.sum())],
                before=before, after=after, gapBefore=gap_before, gapAfter=gap_after,
                reduction=1 - gap_after / gap_before if gap_before else None,
            ))
    result = dict(
        schema="BKL046_N11B_ACS_ALIGNMENT_SPATIAL_SENSITIVITY_V1",
        shiftReferencePixels=shift, cases=cases, psfMatchingPerformed=False,
        physicalFluxQualified=False, nativeExecutions=0,
    )
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
