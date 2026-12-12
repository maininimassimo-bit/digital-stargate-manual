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
            layers[visit] = (inputs["inverse"] @ np.asarray(measured))[2]*50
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
                contrast = [float(layer[on].mean() - np.median(layer[off])) for layer in layers.values()]
                if field is None and label == "none":
                    item = next(case for case in report["contrasts"] if case["radius"] == r)
                    np.testing.assert_allclose(contrast, item["bilinearShifted"], rtol=1e-10, atol=0)
                rows.append(dict(radius=r, excluded=label, widthBasis=field, target=target,
                                 counts=[int(on.sum()), int(off.sum())], contrast=contrast))

    result = dict(schema="BKL046_N11B_ACS_GAUSSIAN_PSF_SENSITIVITY_V1",
                  cases=rows, empiricalPsfQualified=False, physicalFluxQualified=False, nativeExecutions=0)
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
