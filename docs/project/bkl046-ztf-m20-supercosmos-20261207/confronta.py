"""Cross-check M20 diffuse correlations against independent UKST survey plates."""
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
DRIVER = "BKL046-ZTF-M20-PS1-Continuo-i-20261207/confronta.py"
PINS = {
    DRIVER: "2377ca8b27ae5eed979dd2f0bf0de9e21821cda0213116f32b475b5819d36b49",
    "small-11.fits": "28b750a3ae8d5786c7a6aecfc26303ee1db88e7be59fd8f62ab751c797402c8c",
    "small-12.fits": "9044d2a198ad54207ee3f35e4fdad7368e02d09ee70f3894eecc0928bca12678",
    "plate-11.fits": "2c17c50b036072fd5e3315847000a0e8b5ecbbdcdDC52f76f30bb9f253d6d3e3".lower(),
    "plate-12.fits": "c69b4e09f076443ca8d77918de7fd00a48819ea7c032b295ed2ce29ae8b6a7e9",
}
HOOK = "        report.update(sharedCells=int(len(xs)), shassaPixels=len(slots), cases=cases)"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(base, name):
    data = (base / name).read_bytes()
    need(sha256(data).hexdigest() == PINS[name], "SOURCE:" + name)
    return data


def main(root, work):
    driver = root / DRIVER
    source = pinned(root, DRIVER).decode("utf-8-sig")
    need(source.count(HOOK) == 1, "M20_PROXY_HOOK")
    result = {}

    def analyze(np, tools, base, slots, header, data, corr):
        fits, wcs = tools["fits"], tools["WCS"]
        original = wcs(header, fix=False).celestial
        ix, iy = np.asarray(sorted(slots)).T
        axis = np.arange(-8, 9)/4
        dx, dy = np.meshgrid(axis, axis)
        sky = original.pixel_to_world(ix[:, None] + dx.ravel(), iy[:, None] + dy.ravel())

        def sample(name, plate, filter_name):
            def read(leaf, size):
                raw = gzip.decompress(pinned(HERE, leaf))
                file = BytesIO(raw)
                h = fits.Header.fromfile(file)
                offset = file.tell()
                need(h["FIELDNUM"] == "794" and h["PLATENUM"] == plate and h["FILTER"] == filter_name
                     and h["NAXIS1"] == h["NAXIS2"] == size and h["BITPIX"] == -32
                     and "BSCALE" not in h and "BZERO" not in h, "UKST_PLATE")
                rows = (len(raw) - offset) // (4*size)
                need(0 < rows < size, "UKST_PARTIAL_ROWS")
                values = np.frombuffer(raw, dtype=">f4", count=rows*size, offset=offset).reshape(rows, size)
                return h, values

            def projection(h):
                keys = ("CRVAL1", "CRVAL2", "CRPIX1", "CRPIX2", "CTYPE1", "CTYPE2",
                        "CD1_1", "CD1_2", "CD2_1", "CD2_2", "EQUINOX")
                tangent = fits.Header([(k, h[k]) for k in keys] + [("RADESYS", h["RADECSYS"])])
                return wcs(tangent, fix=False).celestial
            def coordinates(h, image, target):
                a, b = projection(h).world_to_pixel(target)
                valid = np.isfinite(a) & np.isfinite(b)
                x = np.rint(np.where(valid, a, 0)).astype(int)
                y = np.rint(np.where(valid, b, 0)).astype(int)
                height, width = image.shape
                inside = valid & (x >= 0) & (x < width) & (y >= 0) & (y < height)
                values = np.asarray(image[np.clip(y, 0, height-1), np.clip(x, 0, width-1)], dtype=float)
                values[~inside] = np.nan
                return values

            h, image = read(name, 1930)
            small_header, small = read(name.replace("plate-", "small-"), 536)
            sample_x, sample_y = np.meshgrid(np.arange(32, 500, 7), np.arange(32, 450, 7))
            same_sky = projection(small_header).pixel_to_world(sample_x, sample_y)
            other = coordinates(h, image, same_sky)
            expected = small[sample_y, sample_x]
            comparable = np.isfinite(other) & np.isfinite(expected)
            same_count = int(np.count_nonzero(other[comparable] == expected[comparable]))
            count = int(comparable.sum())
            print(name, count, same_count, float(np.median(np.abs(other[comparable]-expected[comparable]))))
            need(count > 3000 and same_count / count > .99, "UKST_OVERLAP_REPLAY")
            return dict(plate=plate, filter=filter_name, date=h["DATE-OBS"],
                        completeRows=int(image.shape[0]), declaredRows=h["NAXIS2"],
                        independentCutoutComparable=count, independentCutoutEqual=same_count), coordinates(h, image, sky)
        ha_info, ha = sample("plate-11.fits", "19381", "HA659")
        sr_info, sr = sample("plate-12.fits", "18557", "OG590")
        matched = np.isfinite(ha) & np.isfinite(sr)
        good = matched.sum(axis=1) >= 232
        need(good.sum() >= 100, "UKST_COMMON_APERTURES")
        ha = np.nanmedian(np.where(matched[good], ha[good], np.nan), axis=1)
        sr = np.nanmedian(np.where(matched[good], sr[good], np.nan), axis=1)
        x, y = data[good, :2].T
        ps1, ztf, ps1_i, shassa = data[good, 2:].T
        fields = np.column_stack((ps1, ztf, shassa, ha))
        plane = tools["plane_basis"](x, y)
        groups = (x >= np.median(x)).astype(int) + 2*(y >= np.median(y)).astype(int)
        panels = {}
        for label, inputs in (("plane", ()), ("planeAndShortRed", (sr,)),
                              ("planeAndShortRedAndPS1i", (sr, ps1_i))):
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
        labels = ("PS1-r", "ZTF-r", "SHASSA-Halpha-sm", "UKST-Halpha-on-band")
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
                    for a, b in ((0, 2), (0, 3), (1, 2), (1, 3), (2, 3))}
            cases[key] = dict(shassaPixels=int(selected.sum()), scores=outcomes)
        result.update(priorShassaPixels=len(slots), commonShassaPixels=int(good.sum()), cases=cases,
                      entireFieldProxyRank=corr(np, ps1_i, sr),
                      matchedSubsamples=int(matched[good].sum()), haPlate=ha_info, shortRedPlate=sr_info)

    scope = dict(__name__="m20_shs", __file__=str(driver), analyze=analyze)
    source = source.replace(HOOK, "        analyze(np,tools,base,slots,hdr,data,corr)\n" + HOOK)
    exec(compile(source, str(driver), "exec"), scope)
    previous = scope["main"](root, work)
    need(previous["result"]["shassaPixels"] == result["priorShassaPixels"] == 371
         and len(result["cases"]) == 6, "PARENT_COVERAGE")
    return dict(schema="BKL046_M20_SUPERCOSMOS_SUPPORT_V1", pins=PINS, result=result,
                independentSurvey=True, calibratedLineFlux=False, shortRedContainsHalpha=True,
                contemporaneousPlates=False, exactAngularResponseMatched=False,
                scientificClosures=0, nativeExecutions=0)


if __name__ == "__main__":
    result = main(Path(sys.argv[1]), Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
