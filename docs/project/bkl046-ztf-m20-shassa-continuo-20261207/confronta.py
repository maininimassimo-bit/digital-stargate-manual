"""Compare M20 r and SHASSA H-alpha with the dual-window continuum map."""
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
DRIVER = "BKL046-ZTF-M20-PS1-Continuo-i-20261207/confronta.py"
PINS = {
    DRIVER: "2377ca8b27ae5eed979dd2f0bf0de9e21821cda0213116f32b475b5819d36b49",
    "153du.mn.fits.gz": "cc765f519be2d6c99ba69e895c125d2d3ab4482cecb60a7956e8ca7baa763255",
    "153.fl.fits.gz": "14fd0ae0f428cc5b40ad692101b293bae102dd4e1d0671e98be8cdd64768dfdf",
    "153h3.mn.fits.gz": "0a2deb4425e518bc990f9d678d9874a87cce0eacfdd596ca9681c3b7127c31f5",
}
HOOK = "        report.update(sharedCells=int(len(xs)), shassaPixels=len(slots), cases=cases)"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(base, name):
    path = base / name
    need(sha256(path.read_bytes()).hexdigest() == PINS[name], "SOURCE:" + name)
    return path


def main(root, work):
    driver = pinned(root, DRIVER)
    source = driver.read_text(encoding="utf-8-sig")
    need(source.count(HOOK) == 1, "M20_PROXY_HOOK")
    result = {}

    def analyze(np, tools, base, slots, header, data, corr):
        fits, wcs = tools["fits"], tools["WCS"]
        original = wcs(header, fix=False).celestial
        ix, iy = np.asarray(sorted(slots)).T
        axis = np.arange(-2, 3)
        dx, dy = np.meshgrid(axis, axis)
        sky = original.pixel_to_world(ix[:, None] + dx.ravel(), iy[:, None] + dy.ravel())

        def strata(name, filter_name):
            with fits.open(pinned(HERE, name)) as opened:
                entry = opened[0]
                h = entry.header
                need(h["OBJECT"] == "153" and h["FILTER"] == filter_name and h["BUNIT"] == "dR",
                     "SHASSA_PRODUCT")
                a, b = wcs(h, fix=False).celestial.world_to_pixel(sky)
                valid = np.isfinite(a) & np.isfinite(b)
                x = np.rint(np.where(valid, a, 0)).astype(int)
                y = np.rint(np.where(valid, b, 0)).astype(int)
                height, width = entry.data.shape
                inside = valid & (x >= 0) & (x < width) & (y >= 0) & (y < height)
                values = np.asarray(entry.data[np.clip(y, 0, height-1), np.clip(x, 0, width-1)], dtype=float)
                values[~inside] = np.nan
                return values / 10

        continuum = strata("153du.mn.fits.gz", "Dual Continuum")
        unsmoothed = strata("153.fl.fits.gz", "3.0 nm H-Alpha")
        on_band = strata("153h3.mn.fits.gz", "3.0 nm H-Alpha")
        good = np.isfinite(continuum).sum(axis=1) >= 20
        good &= np.isfinite(unsmoothed[:, 12]) & np.isfinite(on_band[:, 12])
        need(good.sum() >= 100, "DUAL_WINDOW_SUPPORT")
        x, y = data[good, :2].T
        ps1, ztf, ps1_i, ha = data[good, 2:].T
        cont = np.nanmedian(continuum[good], axis=1)
        fields = np.column_stack((ps1, ztf, ha, unsmoothed[good, 12], on_band[good, 12]))
        plane = tools["plane_basis"](x, y)
        groups = (x >= np.median(x)).astype(int) + 2*(y >= np.median(y)).astype(int)
        panels = {}
        for label, inputs in (("plane", ()), ("planeAndPS1i", (ps1_i,)),
                              ("planeAndSHASSAContinuum", (cont,)),
                              ("planeAndBoth", (ps1_i, cont))):
            adjusted = np.empty_like(fields)
            for group in range(4):
                train = groups != group
                columns = []
                for item in inputs:
                    sd = item[train].std()
                    need(sd > 0, "CONTINUUM_VARIATION")
                    columns.append((item - item[train].mean()) / sd)
                design = np.column_stack((plane, *columns))
                need(np.linalg.matrix_rank(design[train]) == design.shape[1], "REGRESSION_RANK")
                coef = np.linalg.lstsq(design[train], fields[train], rcond=None)[0]
                adjusted[~train] = fields[~train] - design[~train] @ coef
            panels[label] = adjusted
        labels = ("PS1-r", "ZTF-r", "SHASSA-Halpha-sm", "SHASSA-Halpha-fl", "SHASSA-on-band")
        cases = {}
        for key, case in base["cases"].items():
            width = int(key.split("/")[-1].removesuffix("px"))
            selected = tools["filament"](x, y, case["centerXY"], width) >= np.exp(-2.)
            outcomes = {}
            for model, panel in panels.items():
                outcomes[model] = {labels[a] + "/" + labels[b]: {
                    "rank": corr(np, panel[selected, a], panel[selected, b]),
                    "omittedQuadrants": [corr(np, panel[selected & (groups != g), a],
                                               panel[selected & (groups != g), b]) for g in range(4)]}
                    for a in (0, 1) for b in (2, 3, 4)}
            cases[key] = dict(shassaPixels=int(selected.sum()), scores=outcomes)
        result.update(priorShassaPixels=len(slots), commonShassaPixels=int(good.sum()), cases=cases,
                      entireFieldProxyRank=corr(np, ps1_i, cont))

    scope = dict(__name__="m20_dual_window", __file__=str(driver), analyze=analyze)
    source = source.replace(HOOK, "        analyze(np,tools,base,slots,hdr,data,corr)\n" + HOOK)
    exec(compile(source, str(driver), "exec"), scope)
    previous = scope["main"](root, work)
    need(previous["result"]["shassaPixels"] == result["priorShassaPixels"] == 371
         and len(result["cases"]) == 6, "PARENT_COVERAGE")
    return dict(schema="BKL046_M20_SHASSA_DUAL_CONTINUUM_V1", pins=PINS, result=result,
                continuumMeasuredOffLine=True, sharedReductionWithShassaHalpha=True,
                continuumCalibrationQualified=False, exactAngularResponseMatched=False,
                scientificClosures=0, nativeExecutions=0)


if __name__ == "__main__":
    result = main(Path(sys.argv[1]), Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream,
                  sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
