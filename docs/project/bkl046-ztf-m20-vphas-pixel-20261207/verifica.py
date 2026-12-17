"""Read the matched VPHAS+ pair and associated confidence maps on the frozen M20 grid."""
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys


COVERAGE = "BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207/copertura.py"
PINS = {
    COVERAGE: "4a7f164a0f614ac9ff94d1f59df9f7e9df3d9b2bd3f764975b86ff1ebe1ae8cd",
    "ha-full.fz": "e6f772533992da71b11343e85ce339ac46932a70d7eb130035c8975149573420",
    "r-full.fz": "9814349fcf073d89bdda87f6a41dde8ec5a2051a0ed74a1acda36421f7b8e7d9",
    "ha-weight.fz": "81e5011e5896c8d6c05e099e2dbdfd4a4cef3f34b08e613e3f48cb2daa1d0b00",
    "r-weight.fz": "50143a783c1b8c8dd960f708a74ebb44d1a60181175517a75a7ed5257ab1ba88",
    "ha.fits": "a8f2f0477ae6b523c1a83b1ec0981decbd4e67a52e9d3f5697b710abdfc9a3f1",
    "r.fits": "7a0378e5fda26e20bc933bfc0184a45be69801afc51d3f7a7e7af9a4f9316be3",
}
HOOK = "        old_distance={label:float(center.separation(SkyCoord(*value,unit=u.deg)).deg)"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(base, name):
    path = base / name
    with path.open("rb") as stream:
        need(file_digest(stream,"sha256").hexdigest() == PINS[name], "SOURCE:" + name)
    return path


def main(root, work, assets):
    driver = pinned(root, COVERAGE)
    source = driver.read_text(encoding="utf-8-sig")
    positions = runpy.run_path(str(driver))["positions"]
    need(source.count(HOOK) == 1, "COVERAGE_HOOK")
    result = {}

    def analyze(np, tools, base, xs, ys, sky, clean, visits):
        fits, wcs = tools["fits"], tools["WCS"]
        samples = {}
        for tag, band in (("ha", "NB_659"), ("r", "r_SDSS")):
            with ExitStack() as stack:
                full = stack.enter_context(fits.open(pinned(assets, tag+"-full.fz")))
                weight = stack.enter_context(fits.open(pinned(assets, tag+"-weight.fz")))
                tiled = stack.enter_context(fits.open(pinned(assets, tag+".fits")))
                need(full[0].header["FILTER"] == tiled[0].header["FILTER"] == band
                     and full[0].header["DATE-OBS"] == tiled[0].header["DATE-OBS"], "FILTER_OR_DATE")
                need(len(full) == len(weight) == 33 and set(h.name for h in full) == set(h.name for h in weight),
                     "CONFIDENCE_EXTENSION_ROSTER")
                found = np.zeros(clean.shape, dtype=bool)
                flux = np.full(clean.shape, np.nan, dtype=float)
                confidence = np.full(clean.shape, -1, dtype=int)
                chip = np.full(clean.shape, -1, dtype=int)
                summary = {}
                for ext in full[1:]:
                    _, inside, ix, iy = positions(np, wcs(ext.header).celestial, sky, ext.shape)
                    if not inside.any():
                        continue
                    need(not (found & inside).any(), "CCD_OVERLAP")
                    ancillary = weight[ext.name]
                    need(ext.shape == ancillary.shape == (4100, 2048) and ancillary.data.dtype.kind == "i",
                         "CONFIDENCE_SHAPE_OR_TYPE")
                    cut = tiled[ext.name]
                    _, cut_inside, cx, cy = positions(np, wcs(cut.header).celestial, sky, cut.shape)
                    compare = inside & cut_inside
                    need(compare.any(), "SODA_CCD_VALIDATION_SUPPORT")
                    full_array = ext.data
                    comparable = np.count_nonzero(full_array[iy[compare], ix[compare]] == cut.data[cy[compare], cx[compare]])
                    need(int(comparable) == int(compare.sum()), "SODA_AND_ARCHIVE_PIXEL_MISMATCH")
                    flux[inside] = full_array[iy[inside], ix[inside]]
                    confidence[inside] = ancillary.data[iy[inside], ix[inside]]
                    chip[inside] = int(ext.name.split("#")[1])
                    found |= inside
                    summary[ext.name] = dict(sampleCount=int(inside.sum()), cutoutCompared=int(compare.sum()),
                                             cutoutExact=int(comparable), magZeroPoint=ext.header["MAGZPT"],
                                             photZeroPoint=ext.header["PHOTZP"],
                                             seeingPixels=ext.header.get("SEEING"),
                                             minConfidence=int(confidence[inside].min()),
                                             maxConfidence=int(confidence[inside].max()))
                need(len(summary) == 8 and found.any(), "FROZEN_FIELD_CCD_COUNT")
                samples[tag] = dict(flux=flux, confidence=confidence, chip=chip, found=found, detectors=summary)

        ha, red = (samples[label] for label in ("ha", "r"))
        finite = ha["found"] & red["found"] & np.isfinite(ha["flux"]) & np.isfinite(red["flux"])
        ztf = np.full(clean.shape, True)
        for _, projection, image, dq in visits:
            _, inside, ix, iy = positions(np, projection, sky, image.shape)
            ztf &= inside & np.isfinite(image[iy, ix]) & (dq[iy, ix] == 0)
        quality = {}
        for threshold in (0, 50, 90, 100):
            paired = finite & (ha["confidence"] > 0) & (red["confidence"] > 0)
            paired &= (ha["confidence"] >= threshold) & (red["confidence"] >= threshold)
            usable = paired.sum(axis=1) >= 20
            fully_matched = paired & ztf & clean
            consensus = fully_matched.sum(axis=1) >= 20
            apertures = {}
            for key, case in base["cases"].items():
                width = int(key.split("/")[-1].removesuffix("px"))
                selected = tools["filament"](xs, ys, case["centerXY"], width) >= np.exp(-2.)
                apertures[key] = dict(grid=int(selected.sum()), covered=int((selected & usable).sum()),
                                      strictZtfAndPs1=int((selected & consensus).sum()))
            quality[str(threshold)] = dict(samples=int(paired.sum()), cells=int(usable.sum()),
                                           strictZtfAndPs1Cells=int(consensus.sum()), apertures=apertures)
        result.update(
            pairedFiniteSamples=int(finite.sum()), sameChipSamples=int((finite & (ha["chip"] == red["chip"])).sum()),
            quality=quality, detectors={label: x["detectors"] for label, x in samples.items()},
            commonCellRule="at least 20 of the same 25 projected samples",
        )

    scope = dict(__name__="m20_vphas_pixels", analyze=analyze)
    source = source.replace(HOOK, "        analyze(np,tools,base,xs,ys,sky,clean,visits)\n" + HOOK)
    exec(compile(source, str(driver), "exec"), scope)
    scope["main"](root, work)
    need(result["pairedFiniteSamples"] > 0, "NO_PAIRED_PIXELS")
    return dict(schema="BKL046_M20_VPHAS_MATCHED_PIXELS_V1", pins=PINS, result=result,
                photometricContinuumQualified=False, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    result = main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
