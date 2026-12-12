import itertools
import json
from hashlib import sha256
from pathlib import Path
import sys


def load_pinned(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Frozen input changed: {path.name}")
    return data


def main():
    directory, runtime, support, archive = map(Path, sys.argv[1:])
    alignment = archive / "BKL046-N11B-ACS-allineamento-visite-20261203"
    loader = alignment / "verifica.py"
    source = load_pinned(loader, "2d510ad05aaa905f7d8514fcba611fbd9292cc2b8953b082870a31b20684c4ea").decode()
    report = json.loads(load_pinned(alignment / "riscontro.json", "aec162df9f89bf64df9e9dcc913a999721a7d48d022a98c950a5ce0932f73890"))
    psf_report = json.loads(load_pinned(
        archive / "BKL046-N11B-ACS-sensibilita-PSF-20261203" / "riscontro.json",
        "22bda9c3f5efa12b88fba55ac8bac70d351c05de80459a0acd8259cf148d3f46",
    ))
    widths = json.loads(load_pinned(
        archive / "BKL046-N11B-ACS-diagnostica-PSF-20261203" / "riscontro.json",
        "bc4fee78c5b6e5d5eccf9fdba8caab897db99c9885077998aea44bb0e655d166",
    ))["bands"]
    start, rest = source.split("    def highpass(image,mask):", 1)
    sky_statement = '    sky,clear=loaded["loaded"]["grids"]["N11B"]'
    _, model = rest.split(sky_statement, 1)
    model, _ = model.split("    predictions={}", 1)
    shift = report["shiftReferencePixels"]
    code = start + f"    shift=np.asarray({shift!r})\n" + sky_statement + model + "    return locals()\n"
    namespace = {"__file__": str(loader)}
    args = sys.argv
    try:
        sys.argv = [str(loader), str(directory), str(runtime), str(support), str(archive)]
        exec(compile(code, str(loader), "exec"), namespace)
        inputs = namespace["main"]()
    finally:
        sys.argv = args

    np = inputs["np"]
    from scipy.ndimage import gaussian_filter, map_coordinates

    grids = {
        "01": inputs["sky"],
        "02": inputs["reference"].pixel_to_world(inputs["rx"] + shift[0], inputs["ry"] + shift[1]),
    }
    images = inputs["source_images"]
    curves = inputs["loaded"]["filters"]
    coordinates = {(visit, band): image[0].world_to_pixel(grids[visit])
                   for (visit, band), image in images.items()}
    for _, image, valid, _ in images.values():
        if not (valid.all() and np.isfinite(image).all()):
            raise ValueError("Smoothing would propagate invalid pixels")

    candidates = [(None, None)] + [
        (field, target)
        for field in ("medianFwhmArcsec", "commonMedianFwhmArcsec")
        for target in (.15, .20, .30)
    ]
    outputs = {}
    support_all = inputs["clear"].copy()
    for field, target in candidates:
        layers = {}
        for visit in grids:
            measured = []
            for band in curves:
                _, image, valid, conversion = images[visit, band]
                start_width = widths[f"{visit}-{band}"][field] if field else None
                sigma = np.sqrt(target**2 - start_width**2) / (2.354820045*.05) if field else 0
                border = int(np.ceil(5*sigma))
                sx, sy = coordinates[visit, band]
                support_all &= (sx >= border) & (sy >= border)
                support_all &= (sx < image.shape[1]-1-border) & (sy < image.shape[0]-1-border)
                view = gaussian_filter(image, sigma, mode="constant", truncate=5) if field else image
                sampled = map_coordinates(view, [sy, sx], order=1, mode="constant", cval=np.nan, prefilter=False)
                measured.append(sampled*conversion)
            layers[visit] = inputs["inverse"][2, :, None] * np.asarray(measured) * 50
        outputs[field, target] = layers

    center = np.argmin(inputs["rad"])
    east = inputs["rx"] >= inputs["rx"][center]
    north = inputs["ry"] >= inputs["ry"][center]
    masks = {"none": np.zeros_like(east), "x+y+": east & north,
             "x-y+": ~east & north, "x-y-": ~east & ~north, "x+y-": east & ~north}
    rows = []
    for r in (3, 5):
        aperture = inputs["rad"] <= r
        for label, rejected in masks.items():
            inside = aperture & ~rejected
            outside = inputs["ring"] & ~rejected
            on, off = inside & support_all, outside & support_all
            if min(on.sum()/inside.sum(), off.sum()/outside.sum()) < .5:
                raise ValueError("Insufficient common support")
            for (field, target), layers in outputs.items():
                expected = next(case for case in psf_report["cases"] if
                                (case["radius"], case["excluded"], case["widthBasis"], case["target"]) ==
                                (r, label, field, target))
                if expected["counts"] != [int(on.sum()), int(off.sum())]:
                    raise ValueError("Common support drift")
                unit = np.ones(len(curves))

                def contrast(first, second):
                    values = []
                    for array, gain in zip(layers.values(), (first, second), strict=True):
                        line = np.sum(array * gain[:, None], axis=0)
                        values.append(line[on].mean() - np.median(line[off]))
                    return np.asarray(values)

                baseline = contrast(unit, unit)
                np.testing.assert_allclose(baseline, expected["contrast"], rtol=1e-10, atol=0)
                np.testing.assert_allclose(contrast(unit*1.02, unit*1.02), baseline*1.02, rtol=1e-10, atol=0)
                for mode in ("commonByBand", "opposedBetweenVisits"):
                    values = []
                    for corner in itertools.product((-.02, .02), repeat=len(curves)):
                        shift_by_band = np.asarray(corner)
                        second = unit + shift_by_band if mode == "commonByBand" else unit - shift_by_band
                        values.append(contrast(unit+shift_by_band, second))
                    values = np.asarray(values)
                    difference = values[:,1] - values[:,0]
                    rows.append(dict(radius=r, excluded=label, widthBasis=field, target=target,
                                     mode=mode, vertices=len(values), baseline=baseline.tolist(),
                                     signPreservedBoth=int((np.sign(values)==np.sign(baseline)).all(axis=1).sum()),
                                     differenceRange=[float(difference.min()), float(difference.max())],
                                     contrastRange=[values.min(axis=0).tolist(),values.max(axis=0).tolist()]))

    result = dict(schema="BKL046_N11B_ACS_JOINT_PSF_GAIN_SENSITIVITY_V1",
                  gainsFractionalAmplitude=.02, baselineCasesVerified=len(rows)//2, cases=rows,
                  empiricalPsfQualified=False, physicalFluxQualified=False, nativeExecutions=0)
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
