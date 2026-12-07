"""Compare M20 r and H-alpha on common support with a PS1 i-band continuum proxy."""
from contextlib import ExitStack
from hashlib import file_digest
from io import BytesIO
from itertools import combinations
import gzip
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
DRIVER = "BKL046-ZTF-M20-PS1-Contrasti-Appaiati-20261207/confronta.py"
COVERAGE = "BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207/copertura.py"
HA = "BKL046-M8-M20-SHASSA-riferimento-v1/153.sm.fits.gz"
PINS = {
    DRIVER: "6eb236692ef9a14a1fcce4790efa6cb87b1e703de15b4c44538772306e4f8752",
    COVERAGE: "4a7f164a0f614ac9ff94d1f59df9f7e9df3d9b2bd3f764975b86ff1ebe1ae8cd",
    HA: "8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f",
    "stack.fits": "96670a4eaeecf371805c132dc6e4f25bd8a043c3019fdf08ff6402fc80b05e5e",
    "stack.wt.fits": "239a0d74e0c34e7cacd2a921cccf98df0469ad89477d9e3d483afdcda04e1f95",
    "mask-original.fits": "fb781207362ced38c82609b1e7b281c5bb76b87c428ac6b9b40944dd36bb5605",
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(base, name):
    path = base / name
    with path.open("rb") as stream:
        need(file_digest(stream, "sha256").hexdigest() == PINS[name], "SOURCE:" + name)
    return path


def main(root, work):
    driver = pinned(root, DRIVER)
    source = driver.read_text(encoding="utf-8-sig")
    positions = runpy.run_path(str(pinned(root, COVERAGE)))["positions"]
    report = {}

    def add_continuum(np, tools, sky, matched):
        wcs = tools["WCS"]
        with ExitStack() as stack:
            fits = tools["fits"]
            science = stack.enter_context(fits.open(pinned(HERE, "stack.fits"), memmap=False))[0]
            weight = stack.enter_context(fits.open(pinned(HERE, "stack.wt.fits"), memmap=False))[0]
            mask_file = stack.enter_context(fits.open(pinned(HERE, "mask-original.fits"), memmap=False))
            masks = [hdu for hdu in mask_file if hdu.header.get("NAXIS") == 2 and hdu.data is not None]
            need(science.data.shape == weight.data.shape == (4600, 4600) and len(masks) == 1,
                 "I_STACK_SHAPE")
            mask = masks[0]
            need(mask.data.dtype.kind == "u" and mask.data.dtype.itemsize == 2, "I_MASK_UINT16")
            coords, inside, ix, iy = positions(np, wcs(science.header).celestial, sky, science.data.shape)
            wc, wi, wx, wy = positions(np, wcs(weight.header).celestial, sky, weight.data.shape)
            need(np.array_equal(wi, inside) and inside.any()
                 and np.max(np.abs(wc[inside] - coords[inside])) < 1e-4, "I_WEIGHT_WCS")
            _, mi, mx, my = positions(np, wcs(mask.header).celestial, sky, mask.data.shape)
            values, weights = science.data[iy, ix], weight.data[wy, wx]
            clean = inside & wi & mi & np.isfinite(values) & np.isfinite(weights) & (weights > 0) & (mask.data[my, mx] == 0)
            report["priorSharedSamples"] = int(matched.sum())
            report["priorSharedCellsAtLeast20of25"] = int((matched.sum(axis=1) >= 20).sum())
            report["retainedSharedSamples"] = int((matched & clean).sum())
        return values, matched & clean

    def compare_coarse(np, tools, base, xs, ys, sky, measurements, continuum):
        with tools["fits"].open(BytesIO(gzip.decompress(pinned(root, HA).read_bytes()))) as hdus:
            hdr = hdus[0].header
            need(hdr["BUNIT"] == "dR", "SHASSA_UNITS")
            image = hdus[0].data.astype(float)
            xx, yy = tools["WCS"](hdr, fix=False).celestial.world_to_pixel(sky)
        slots = {}
        for index, (x, y) in enumerate(zip(xx, yy, strict=True)):
            if np.isfinite([x, y]).all():
                i, j = round(x), round(y)
                if 0 <= i < image.shape[1] and 0 <= j < image.shape[0] and np.isfinite(image[j, i]):
                    slots.setdefault((i, j), []).append(index)
        need(len(slots) >= 60 and measurements.shape[0] == 5, "COARSE_SUPPORT")
        photometry = [measurements[0], np.median(measurements[1:], axis=0), continuum]
        data = np.array([[np.mean(xs[m]), np.mean(ys[m]), *(np.median(v[m]) for v in photometry), image[j, i]/10]
                         for (i, j), m in sorted(slots.items())])
        x, y = data[:, :2].T
        fields = data[:, 2:]
        plane = tools["plane_basis"](x, y)
        groups = (x >= np.median(x)).astype(int) + 2*(y >= np.median(y)).astype(int)
        adjusted = np.empty_like(fields)
        residual = np.empty_like(fields[:, [0, 1, 3]])
        for group in range(4):
            training = groups != group
            need(training.any() and (~training).any(), "FIELD_QUADRANTS")
            need(np.linalg.matrix_rank(plane[training]) == 3, "PLANE_RANK")
            coeff = np.linalg.lstsq(plane[training], fields[training], rcond=None)[0]
            adjusted[~training] = fields[~training] - plane[~training] @ coeff
            i_center = fields[training, 2].mean()
            i_sigma = fields[training, 2].std()
            need(i_sigma > 0, "I_PROXY_VARIATION")
            model = np.column_stack((plane, (fields[:, 2] - i_center) / i_sigma))
            need(np.linalg.matrix_rank(model[training]) == 4, "I_PROXY_RANK")
            panel = fields[:, [0, 1, 3]]
            weights = np.linalg.lstsq(model[training], panel[training], rcond=None)[0]
            residual[~training] = panel[~training] - model[~training] @ weights
        corr = scope["correlation"]
        labels = ("PS1-r", "ZTF-r", "PS1-i", "SHASSA-Halpha")
        cases = {}
        for key, case in base["cases"].items():
            width = int(key.split("/")[-1].removesuffix("px"))
            selected = tools["filament"](x, y, case["centerXY"], width) >= np.exp(-2.)
            outcomes = {}
            for name, panel, names in (("plane", adjusted.T, labels),
                    ("planeAndContinuumProxy", residual.T, (labels[0], labels[1], labels[3]))):
                outcomes[name] = {names[a] + "/" + names[b]: {
                    "rank": corr(np, panel[a, selected], panel[b, selected]),
                    "omittedQuadrants": [corr(np, panel[a, selected & (groups != g)], panel[b, selected & (groups != g)])
                                         for g in range(4)]}
                    for a, b in combinations(range(len(names)), 2)}
            cases[key] = dict(shassaPixels=int(selected.sum()), scores=outcomes)
        report.update(sharedCells=int(len(xs)), shassaPixels=len(slots), cases=cases)

    hook = "        usable=matched.sum(axis=1)>=20"
    hook2 = "        controls=np.array([np.median(measurements[1:],axis=0)])"
    need(source.count(hook) == source.count(hook2) == 1, "PINNED_DRIVER_HOOKS")
    source = source.replace(hook, "        i_values, matched = add_continuum(np,tools,sky,matched)\n" + hook)
    source = source.replace(hook2, """        i_cell = np.array([np.median(row[select]) for row,select in zip(i_values[usable],good,strict=True)])
        compare_coarse(np,tools,base,xs[usable],ys[usable],sky[usable,12],measurements,i_cell)
""" + hook2)
    scope = dict(__name__="m20_continuum", add_continuum=add_continuum, compare_coarse=compare_coarse)
    exec(compile(source, str(driver), "exec"), scope)
    scope["main"](root, work)
    need(report["priorSharedCellsAtLeast20of25"] == 1296
         and 0 < report["sharedCells"] <= 1296 and len(report["cases"]) == 6, "SUPPORT")
    return dict(schema="BKL046_M20_PS1_I_PROXY_V1", pins=PINS, result=report,
                calibratedRedContinuum=False, matchedAngularResponse=False,
                scientificClosures=0, nativeExecutions=0)


if __name__ == "__main__":
    result = main(Path(sys.argv[1]), Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
