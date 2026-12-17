"""Compare M20 diffuse structure on the quality-qualified VPHAS+ pair."""
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys


CONTROLS = "BKL046-ZTF-M20-VPHAS-Pixel-20261207/"
DRIVER = CONTROLS + "verifica.py"
PREVIOUS = CONTROLS + "riscontro.json"
SCALES = "BKL046-ZTF-Fondo-Contrasti-Osservati-20261207/contrasti.py"
MATCHED = "BKL046-ZTF-M20-PS1-Contrasti-Appaiati-20261207/confronta.py"
SHASSA = "BKL046-M8-M20-SHASSA-riferimento-v1/153.sm.fits.gz"
PINS = {
    DRIVER: "92568e50aad54801f44dae6884c639cdc0172d8ee74952b974afd48794dc7e74",
    PREVIOUS: "bc5ed7b809200b49cec7ee192075c795c66d2171304ad81a64715078884a17f8",
    SCALES: "59fb95288386371cad68f71a4d7beca619b1e3a7ccd5f6e1db892a4d4357cc5a",
    MATCHED: "6eb236692ef9a14a1fcce4790efa6cb87b1e703de15b4c44538772306e4f8752",
    SHASSA: "8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f",
}
HOOK = "        result.update("


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(base, name):
    path = base / name
    need(sha256(path.read_bytes()).hexdigest() == PINS[name], "SOURCE:" + name)
    return path


def main(root, work, assets):
    driver = pinned(root, DRIVER)
    source = driver.read_text(encoding="utf-8-sig")
    previous = json.loads(pinned(root, PREVIOUS).read_bytes())
    scales = runpy.run_path(str(pinned(root, SCALES)))["scales"]
    corr = runpy.run_path(str(pinned(root, MATCHED)))["correlation"]
    need(source.count(HOOK) == 1, "PIXEL_HOOK")
    result = {}

    def analyze_common(np, tools, base, xs, ys, sky, clean, visits, ha, red, finite, ztf, positions):
        visit_values = []
        sample_cells = root / "BKL046-ZTF-Filamenti-Forma-Maschera-20261207/fonti"
        tags = [visit[0] for visit in visits]
        _, factors = scales(sample_cells, "M20", tools["acquisition"], tags, tools["fits"], np)
        for (_, projection, image, _), factor in zip(visits, factors, strict=True):
            _, _, ix, iy = positions(np, projection, sky, image.shape)
            visit_values.append(image[iy, ix] * factor)
        with tools["fits"].open(BytesIO(gzip.decompress(pinned(root, SHASSA).read_bytes()))) as hdus:
            hdr = hdus[0].header
            need(hdr["BUNIT"] == "dR", "SHASSA_UNIT")
            ref = hdus[0].data.astype(float)
            xx, yy = tools["WCS"](hdr, fix=False).celestial.world_to_pixel(sky[:, 12])
        for threshold in (50, 90, 100):
            shared = clean & ztf & finite & (ha["chip"] == red["chip"])
            shared &= (ha["confidence"] >= threshold) & (red["confidence"] >= threshold)
            usable = shared.sum(axis=1) >= 20
            need(int(usable.sum()) == previous["result"]["quality"][str(threshold)]["strictZtfAndPs1Cells"],
                 "PIXEL_SUPPORT_REPLAY")
            good = shared[usable]
            photometry = [np.array([np.median(row[select]) for row, select in zip(
                values[usable], good, strict=True)]) for values in (ha["flux"], red["flux"], *visit_values)]
            vphas_ha, vphas_r, *ztf_nights = photometry
            ztf_median = np.median(np.asarray(ztf_nights), axis=0)
            slots = {}
            for index, (x, y) in enumerate(zip(xx[usable], yy[usable], strict=True)):
                if np.isfinite([x, y]).all():
                    i, j = round(x), round(y)
                    if 0 <= i < ref.shape[1] and 0 <= j < ref.shape[0] and np.isfinite(ref[j, i]):
                        slots.setdefault((i, j), []).append(index)
            need(len(slots) >= 50, "SHASSA_SUPPORT")
            data = np.array([[np.mean(xs[usable][m]), np.mean(ys[usable][m]),
                              *(np.median(v[m]) for v in (ztf_median, vphas_ha, vphas_r)), ref[j, i]/10]
                             for (i, j), m in sorted(slots.items())])
            x, y = data[:, :2].T
            plane = tools["plane_basis"](x, y)
            groups = (x >= np.median(x)).astype(int) + 2*(y >= np.median(y)).astype(int)
            raw = data[:, [2, 3, 5]]
            plane_only, controlled = np.empty_like(raw), np.empty_like(raw)
            slopes = []
            for group in range(4):
                train = groups != group
                proxy = data[:, 4]
                mean = proxy[train].mean()
                sigma = proxy[train].std()
                need(sigma > 0, "R_VARIATION")
                design = np.column_stack((plane, (proxy - mean) / sigma))
                need(np.linalg.matrix_rank(design[train]) == 4 and (~train).any(), "DESIGN_RANK")
                coef = np.linalg.lstsq(plane[train], raw[train], rcond=None)[0]
                plane_only[~train] = raw[~train] - plane[~train] @ coef
                coef = np.linalg.lstsq(design[train], raw[train], rcond=None)[0]
                controlled[~train] = raw[~train] - design[~train] @ coef
                slopes.append(float(coef[-1, 1]/sigma))

            cases = {}
            pairs = ((0, 1, "ZTF-r/VPHAS-NB659"), (0, 2, "ZTF-r/SHASSA-Halpha"),
                     (1, 2, "VPHAS-NB659/SHASSA-Halpha"))
            for key, case in base["cases"].items():
                width = int(key.split("/")[-1].removesuffix("px"))
                selected = tools["filament"](x, y, case["centerXY"], width) >= np.exp(-2.)
                case_report = dict(coarsePixels=int(selected.sum()))
                for name, panel in (("plane", plane_only), ("planeAndVphasR", controlled)):
                    case_report[name] = {label: dict(
                        rank=corr(np, panel[selected, a], panel[selected, b]),
                        omittedQuadrants=[corr(np, panel[selected & (groups != group), a],
                                                  panel[selected & (groups != group), b]) for group in range(4)])
                        for a, b, label in pairs}
                cases[key] = case_report
            result[str(threshold)] = dict(matchedGridCells=int(usable.sum()), coarseShassaPixels=len(slots),
                                          nativeNbPerRSlopesByHeldQuadrant=slopes, cases=cases)

    driver_scope = dict(__name__="m20_vphas_analysis", analyze_common=analyze_common)
    hook = "        analyze_common(np,tools,base,xs,ys,sky,clean,visits,ha,red,finite,ztf,positions)\n"
    exec(compile(source.replace(HOOK, hook + HOOK), str(driver), "exec"), driver_scope)
    support = driver_scope["main"](root, work, assets)
    need(support == previous and set(result) == {"50", "90", "100"}, "SUPPORT_REPORT_REPLAY")
    return dict(schema="BKL046_M20_VPHAS_CONTINUUM_COVARIATE_V1", pins=PINS, measurements=result,
                relativeRankControl=True, calibratedLineFlux=False, matchedAngularResponse=False,
                scientificClosures=0, nativeExecutions=0)


if __name__ == "__main__":
    report = main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
