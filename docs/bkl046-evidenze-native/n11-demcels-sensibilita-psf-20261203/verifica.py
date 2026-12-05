from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Different input {path.name}")
    return value


def main():
    directory, runtime, support, archive = map(Path, sys.argv[1:])
    sys.path[:0] = [str(runtime), str(support)]
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy import units as u
    from astropy.wcs import WCS
    from astropy.wcs.utils import proj_plane_pixel_scales
    from scipy.ndimage import gaussian_filter

    raw = archive / "BKL046-N11-DeMCELS-trasferimento-20261203"
    narrow = archive / "BKL046-N11-DeMCELS-formula-continuo-20261203"
    stellar = archive / "BKL046-N11-DeMCELS-PSF-stelle-comuni-20261203"
    protocol = json.loads(pinned(raw / "protocollo.json", "d8433d4dc4daf57563568ea737699c83095698f3894040075785d09b80a7de31"))
    gaia = json.loads(pinned(raw / "gaia.json", "65572322909103b63d28d3cfd90e1af1760112a7ef29be948d3b4e3f4f651ea7"))
    images = json.loads(pinned(raw / "acquisizione.json", "3961adb4f36fed41bcee6328b2e2eaafa1c44d5ba02f460bad2393cef19c0531"))
    sii = json.loads(pinned(narrow / "sii-acquisizione.json", "dad3ede5a795e791a72a43d9a79f65f9c61410d834f332249353a38a5502263c"))
    reference = json.loads(pinned(narrow / "riscontro.json", "d1a99741845511977027f98f8fad365b1a8cb0b7e71b44bd180468d187778e28"))
    widths = json.loads(pinned(stellar / "riscontro.json", "e7cf594263f41438804f3b441c500222edd156cbfb219ccb55fa004b2ef7ff4a"))["bandPairs"]
    by_location = defaultdict(list)
    for row in widths:
        by_location[row["field"], row["tile"]].append(row)

    bins = np.arange(-8, 8.125, .25)
    x, y = [v.ravel() for v in np.meshgrid(bins, bins)]
    radius = np.hypot(x, y)
    ring = (radius >= 6) & (radius <= 8)
    grids = {}
    for field, (ra, dec) in protocol["centers"].items():
        center = SkyCoord(ra=ra * u.deg, dec=dec * u.deg)
        sky = SkyCoord(lon=x * u.arcsec, lat=y * u.arcsec, frame=center.skyoffset_frame()).icrs
        pin = gaia[field]
        stars = json.loads(pinned(raw / pin["file"], pin["sha256"]))["data"]
        refs = SkyCoord([s["ra"] for s in stars] * u.deg, [s["dec"] for s in stars] * u.deg)
        grids[field] = (sky, sky.match_to_catalog_sky(refs)[1].arcsec >= .8)

    files = [(raw / item["filename"], item, item["kind"]) for item in images]
    files += [(narrow / item["file"], item, item["exposure"]) for item in sii]
    modes = defaultdict(dict)
    for path, item, mode in files:
        pinned(path, item["sha256"])
        field, tile = item["field"], item["tile"]
        with fits.open(path, memmap=True) as hdus:
            wcs = WCS(hdus[0].header).celestial
            scales = proj_plane_pixel_scales(wcs) * 3600
            if max(scales) / min(scales) >= 1.12:
                raise ValueError("Unexpected pixel anisotropy")
            px, py = wcs.world_to_pixel(grids[field][0])
            finite = np.isfinite(px) & np.isfinite(py)
            ix = np.rint(np.where(finite, px, -1)).astype(int)
            iy = np.rint(np.where(finite, py, -1)).astype(int)
            data = hdus[0].data.astype(np.float64, copy=True)
            indices = np.flatnonzero(finite & (ix >= 0) & (iy >= 0) &
                                     (ix < data.shape[1]) & (iy < data.shape[0]))
            modes[field, tile][mode] = (data, (indices, iy[indices], ix[indices]), float(np.sqrt(np.prod(scales))))

    def sample(entry, blur=0.):
        data, (i, py, px), scale = entry
        pixels = np.full(radius.shape, np.nan)
        if blur > 0.:
            sigma = blur / np.sqrt(8 * np.log(2)) / scale
            finite = np.isfinite(data)
            weight = gaussian_filter(finite.astype(float), sigma, mode="constant", cval=0.)[py, px]
            convolved = gaussian_filter(np.where(finite, data, 0.), sigma, mode="constant", cval=0.)[py, px]
            valid = np.isclose(weight, 1., atol=1e-10, rtol=0.)
            pixels[i[valid]] = convolved[valid] / weight[valid]
        else:
            pixels[i] = data[py, px]
        return pixels

    observations = []
    outcomes = []
    for case in reference["rows"]:
        field, tile = case["field"], case["tile"]
        location = field, tile
        entries = modes[location]
        data = {mode: sample(entry) for mode, entry in entries.items()}
        common = grids[field][1] & np.logical_and.reduce([np.isfinite(v) for v in data.values()])
        aperture = radius <= case["radius"]
        on, off = aperture & common, ring & common
        if [on.sum()/aperture.sum(), off.sum()/ring.sum()] != case["support"]:
            raise ValueError("Frozen masks differ")
        def score(v):
            if not (np.isfinite(v[on]).all() and np.isfinite(v[off]).all()):
                raise ValueError("Convolution loses frozen support")
            return float(np.mean(v[on]) - np.median(v[off]))
        def eq6(ha, broad, sulfur):
            return ha - (1480*broad - 160*ha - 100*sulfur) / 1220
        published = score(data["ha_sub_r"])
        if not np.isclose(published, case["published"], rtol=0, atol=1e-10):
            raise ValueError("Frozen published contrast differs")
        observations.append(dict(field=field, tile=tile, radius=case["radius"], published=published,
                                 stellarScenarios=len(by_location[location])))
        for r in ("r.t008", "r.t060"):
            for sulfur in ("N673.t060", "N673.t800"):
                bands = ("N662.t030", r, sulfur)
                unblurred = score(eq6(*(data[mode] for mode in bands)))
                if not np.isclose(unblurred, case["models"][r]["contrast"]["publishedEquation6_"+sulfur],
                                  rtol=0., atol=1e-10):
                    raise ValueError("Frozen reconstruction differs")
                for star in by_location[location]:
                    measured = star["fwhmArcsec"]
                    target = max(measured.values())
                    blur = {mode: float(np.sqrt(max(0., target**2 - measured[mode]**2))) for mode in bands}
                    matched = score(eq6(*(sample(entries[mode], blur[mode]) for mode in bands)))
                    common_blur = blur[bands[0]]
                    control = score(eq6(*(sample(entries[mode], common_blur) for mode in bands)))
                    outcomes.append(dict(field=field, tile=tile, radius=case["radius"],
                                         star=star["gaiaId"], broadBand=r, sulfurBand=sulfur,
                                         targetFwhm=target, blur=blur, published=published,
                                         unblurred=unblurred, matched=matched, sameBlurControl=control))
    if len(observations) != 12 or len(outcomes) != 64:
        raise ValueError("Unexpected scope of PSF sensitivity scenarios")
    report = dict(schema="BKL046_N11_DEMCELS_PSF_SENSITIVITY_V1", baseline=observations, scenarios=outcomes,
                  kernel="Circular Gaussian at empirical FWHM; full finite convolution support required",
                  finalProductPsfKnown=False, nativeExecutions=0)
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
    for band in ("r.t008", "r.t060"):
        for sii_band in ("N673.t060", "N673.t800"):
            rows = [r for r in outcomes if (r["broadBand"], r["sulfurBand"]) == (band, sii_band)]
            pub = np.array([r["published"] for r in rows])
            values = {key: np.array([r[key] for r in rows]) for key in ("unblurred", "matched", "sameBlurControl")}
            scores = {key: dict(signMatches=int((np.sign(value)==np.sign(pub)).sum()),
                                medianAbsError=float(np.median(np.abs(value-pub))),
                                maxChange=float(np.max(np.abs(value-values["unblurred"]))))
                      for key, value in values.items()}
            print(band, sii_band, len(rows), json.dumps(scores))


if __name__ == "__main__":
    main()

