"""Externally replicate the GD153 PSF wing comparison on GRW+70D5824."""
import ast
from collections import defaultdict
import csv
from hashlib import sha256
from io import BytesIO, StringIO
from itertools import product
import json
from math import cos, log, log10, pi, radians, sin, sqrt
from pathlib import Path
import sys
from zipfile import ZipFile


def pin(path, expected):
    raw = path.read_bytes()
    if expected and sha256(raw).hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch: {path}")
    return raw


def obj(path, expected):
    return json.loads(pin(path, expected))


def save(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with path.open("xb") as output:
        output.write(raw)
    return sha256(pin(path, sha256(raw).hexdigest())).hexdigest()


def functions(path, expected, names, scope):
    tree = ast.parse(pin(path, expected))
    body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    assert {node.name for node in body} == set(names)
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), "exec"), scope)
    return [scope[name] for name in names]


def model_score(np, bank, fit, noise, observed):
    design = bank[:, fit]
    weights = 1 / noise[fit]**2
    cross = design @ (weights * observed[fit])
    square = (design * design) @ weights
    assert (square > 0).all()
    score = np.maximum(cross, 0)**2 / square
    pick = int(np.argmax(score))
    amplitude = float(cross[pick] / square[pick])
    assert amplitude > 0
    return pick, amplitude * bank[pick]


def references(np, fits, leggauss, volume, plan, source, report):
    def curve(raw, column):
        with fits.open(BytesIO(raw), memmap=False) as file:
            x, y = (np.array(file[1].data[name], dtype=float) for name in ("WAVELENGTH", column))
        assert np.isfinite([x, y]).all() and (np.diff(x) > 0).all() and (y >= 0).all()
        return x, y

    sed = curve(pin(volume / "BKL046-ACS-GRW-CALSPEC-bandpass-v1" /
                    "grw_70d5824_stiswfcnic_003.fits", source["spectralPin"]), "FLUX")
    lo, hi = source["rangeAngstrom"]
    bands = ("F438W", "F606W", "F814W")
    rates = {}
    ee = {}
    with ZipFile(BytesIO(pin(volume / "BKL046-WFC3-QE-peso-sistema-v1" / "UVIS.zip",
                             source["systemArchive"]))) as archive:
        for chip in (1, 2):
            path = volume / "BKL046-WFC3-EE-ammassi-v1" / f"wfc3uvis{chip}_aper_007_syn.csv"
            for row in csv.DictReader(StringIO(pin(path, source["apertureEE"][str(chip)]).decode())):
                if row["FILTER"] in bands:
                    ee[chip, row["FILTER"]] = float(row[source["apertures"]["10"]])
            for band in bands:
                response = curve(archive.read(f"wfc3_uvis{chip}_{band.lower()}.fits"), "THROUGHPUT")
                assert all(x[0] <= lo < hi <= x[-1] for x, _ in (sed, response))
                knots = np.unique(np.concatenate(([lo, hi], *(x[(x > lo) & (x < hi)] for x, _ in (sed, response)))))
                half = np.diff(knots) / 2
                mid = (knots[1:] + knots[:-1]) / 2
                values = []
                for order in (4, 8):
                    nodes, weights = leggauss(order)
                    wavelength = mid[:, None] + half[:, None] * nodes
                    flux, throughput = (np.interp(wavelength, x, y) for x, y in (sed, response))
                    values.append(float(np.sum(wavelength * flux * throughput * half[:, None] * weights)))
                assert values[1] > 0 and abs(values[0] / values[1] - 1) < 1e-10
                rates[chip, band] = values[1] * plan["collectingAreaCm2"] / (6.62607015e-27 * 2.99792458e18)
    for row in report["cases"]:
        left, right = row["color"].split("-")
        chip = row["chip"]
        color = -2500 * log10(rates[chip, left] / rates[chip, right])
        assert abs(color - row["predictedMmag"]["official"]) < 1e-7
    return rates, ee


def main(output, volume, deps, protocol_hash):
    sys.path.insert(0, str(deps))
    import astropy
    from astropy.io import fits
    import numpy as np
    from numpy.polynomial.legendre import leggauss

    assert (np.__version__, astropy.__version__) == ("2.3.5", "7.2.0")
    p = obj(output / "protocollo.json", protocol_hash)
    source = volume / "BKL046-WFC3-GRW70-riscontro-throughput-v1"
    throughput = obj(source / "protocollo.json", p["throughputProtocol"])
    frozen = obj(source / "riscontro.json", p["throughputReport"])
    accepted = {row["visit"]: row["chip"] for row in frozen["visits"]}
    native = {row["file"]: row for row in frozen["transforms"]}
    assert len(accepted) == 8 and len(native) == 24
    base = obj(volume / "BKL046-WFC3-GRW70-11426-v1" / "protocollo.json", p["measurementProtocol"])
    analytic = obj(volume / "BKL046-GD153-PSF-CALSPEC-v1" / "protocollo.json", p["analyticProtocol"])
    empirical = obj(volume / "BKL046-GD153-ePSF-ali-v1" / "protocollo.json", p["empiricalProtocol"])
    rates, ee = references(np, fits, leggauss, volume, p, throughput, frozen)
    model_path = volume / "BKL046-PSF-ellittica-fuori-griglia-v1" / "misura.py"
    fraction, = functions(model_path, analytic["modelSha256"], ("fractions",), dict(globals(), np=np))
    centers = np.arange(-11, 12)
    nodes, weights = leggauss(analytic["quadratureOrders"][0])
    quadrature = (centers[:, None] + nodes[None, :] / 2, weights)
    offsets = [x / 4 for x in analytic["centroidOffsetQuarterPixels"]]
    assert analytic["centroidOffsetQuarterPixels"] == empirical["centerOffsetsQuarterPixels"]
    shapes = [(1., 0.), *product(analytic["ellipticAspects"], analytic["ellipticAngles"])]
    specs = [(family, width, aspect, angle, x, y)
             for family, width, (aspect, angle), x, y in
             product(analytic["modelFamilies"], analytic["widths"], shapes, offsets, offsets)]
    bank = np.array([fraction(*row, quadrature) for row in specs])
    circular = np.array([i for i, row in enumerate(specs) if row[2] == 1.])
    analytic_banks = {"circular": (bank[circular], [specs[i] for i in circular]), "elliptic": (bank, specs)}
    libraries = volume / "BKL046-WFC3-PSF-lacune-reali-v1"
    lib = obj(libraries / "protocollo.json", empirical["libraryPlanSha256"])
    primary, nearest, sample = functions(libraries / "check_dither_gaps.py", empirical["libraryHelperSha256"],
                                        ("primary", "plane_index", "sample"), dict(np=np, fits=fits, exact=pin, p=lib))
    cubes = {}
    for band, count in lib["focusPlanes"].items():
        root = volume / "BKL046-WFC3-PSF-lacune-P330E-v1"
        cubes[band] = (primary(root / f"PSFSTD_WFC3UV_{band}.fits", (56, 101, 101)),
                       primary(root / f"STDPBF_WFC3UV_{band}.fits", (count, 56, 101, 101)))
    pams = {}
    results, details = [], []
    for label, acquisition_pin, center_pin in throughput["cohorts"]:
        basis = volume / f"BKL046-WFC3-GRW70-{label}-v1"
        acquisition = obj(basis / "acquisizione.json", acquisition_pin)
        table = obj(basis / "riscontro-centro.json", center_pin)
        files = {item["file"]: item for row in acquisition["records"] for item in row["entries"]}
        for row in table["rows"]:
            visit, band, chip, filename = (row[key] for key in ("visit", "band", "chip", "file"))
            if visit not in accepted:
                continue
            assert accepted[visit] == chip and row["state"] == "MEASURED_BOTH_RADII"
            if chip not in pams:
                pam_file = basis / f"UVIS{chip}wfc3_map.fits"
                pams[chip] = fits.getdata(BytesIO(pin(pam_file, base["pam"][str(chip)])))
            raw = pin(basis / "source" / filename, files[filename]["sha256"])
            center = np.array(row["centerXY"])
            cx, cy = np.rint(center).astype(int)
            xx, yy = np.meshgrid(cx + centers, cy + centers)
            r2 = ((xx - center[0])**2 + (yy - center[1])**2).ravel()
            with fits.open(BytesIO(raw), memmap=False) as file:
                header = file[0].header
                sci = file["SCI", 1]
                h = sci.header
                assert (header["TARGNAME"], header["PROPOSID"], header["FILTER"], header["FLUXCORR"],
                        h["CCDCHIP"], h["BUNIT"]) == ("GRW+70D5824", 11907, band, "COMPLETE", chip, "ELECTRONS")
                seconds = float(header["EXPTIME"])
                assert seconds == row["exptimeSeconds"] and seconds > 0
                dx, dy = (abs(float(h[key])) for key in ("LTV1", "LTV2"))
                assert (int(dx), int(dy)) == (dx, dy)
                dx, dy = int(dx), int(dy)
                height, width = sci.shape
                area = pams[chip][dy:dy+height, dx:dx+width]
                assert area.shape == sci.shape and (area > 0).all() and np.isfinite(area).all()
                image = sci.data.astype(float) * area
                error = file["ERR", 1].data.astype(float) * area
                good = (file["DQ", 1].data == 0) & np.isfinite(image) & np.isfinite(error) & (error > 0)
                y, x = np.ogrid[:height, :width]
                radius = (x - center[0])**2 + (y - center[1])**2
                inner, outer = base["skyAnnulus"]
                assert outer <= center[0] < width-outer and outer <= center[1] < height-outer
                annulus = (radius >= inner**2) & (radius <= outer**2)
                sky_support = annulus & good
                assert sky_support.sum() >= base["minSkyFraction"] * annulus.sum()
                sky = float(np.median(image[sky_support]))
                observed = (image[yy, xx] - sky).ravel()
                noise = error[yy, xx].ravel()
                scale = float(h["PHOTFLAM"])
                transform = native[filename]
                assert (scale, float(h["PHTRATIO"])) == (transform["photflam"], transform["phtRatio"])
                factor = transform["phtRatio"] if chip == 2 else 1.
                assert factor > 0 and good[yy, xx].ravel()[r2 <= 100].all()
            for rad in (5, 10):
                value = float(observed[r2 <= rad**2].sum() / seconds)
                assert abs(value * scale / row["fluxCalibratedRadii"][str(rad)] - 1) < 1e-10
                assert abs(value / factor / transform["nativeCountRatePerSecond"][str(rad)] - 1) < 1e-10
            fit, r10 = r2 <= 16, r2 <= 100
            wing = r10 & ~fit
            observed_wing = float(observed[wing].sum())
            assert observed_wing > 0
            ref, fraction_ee = rates[chip, band], ee[chip, band]
            detector = center + [dx, dy]
            (standard, grid_s), (focus, grid_f) = cubes[band]
            node_s, node_f = nearest(grid_s, detector, chip), nearest(grid_f, detector, chip)
            empirical_banks = {}
            for key, index, pool in (("standard", node_s, [(-1, standard[node_s])]),
                                     ("focus", node_f, [(i, focus[i, node_f]) for i in range(0, len(focus), 2)])):
                candidates = [(plane, x, y) for (plane, _), x, y in product(pool, offsets, offsets)]
                templates = [sample(template, xx.ravel()-cx-x, yy.ravel()-cy-y)
                             for (_, template), x, y in product(pool, offsets, offsets)]
                empirical_banks[key] = (np.asarray(templates), [(index, *item) for item in candidates])
            def calibration(electrons):
                return float(electrons / seconds / factor / fraction_ee / ref - 1)

            result = dict(file=filename, visit=visit, band=band, chip=chip, wingPixels=int(wing.sum()),
                          fitPixels=int(fit.sum()), sky=sky, measuredWingElectrons=observed_wing,
                          measuredRelativeToCalSpec=calibration(observed[r10].sum()))
            detail = dict(file=filename, observedWing=observed[wing].tolist(), observedR10=float(observed[r10].sum()),
                          seconds=seconds, flcFactor=factor, ee=fraction_ee, calSpecRate=ref, predictions={})
            for role, (templates, parameters) in (analytic_banks | empirical_banks).items():
                selected, pred = model_score(np, templates, fit, noise, observed)
                result[role] = dict(parameters=parameters[selected], relativeWing=float(pred[wing].sum()/observed_wing-1),
                                    relativeToCalSpec=calibration(pred[r10].sum()))
                detail["predictions"][role] = dict(wing=pred[wing].tolist(), r10=float(pred[r10].sum()))
            results.append(result)
            details.append(detail)
    assert len(results) == 24 and {x["file"] for x in results} == set(native)
    grouped = defaultdict(list)
    for row in results:
        grouped[(row["chip"], row["band"])].append(row)
    summary = []
    for (chip, band), rows in sorted(grouped.items()):
        cell = dict(chip=chip, band=band, exposures=len(rows),
                    measuredMedianAbsCalSpec=float(np.median([abs(r["measuredRelativeToCalSpec"]) for r in rows])))
        for role in ("circular", "elliptic", "standard", "focus"):
            cell[role] = {field: float(np.median([abs(r[role][field]) for r in rows]))
                          for field in ("relativeWing", "relativeToCalSpec")}
        summary.append(cell)
    digest = save(output / "predizioni.json", details)
    report = dict(schema=p["schema"], protocolSha256=protocol_hash, detailsSha256=digest,
                  exposures=len(results), visits=len(accepted), wingPixels=sum(r["wingPixels"] for r in results),
                  scope="one standard, relative recentering, no epoch correction",
                  byChipBand=summary, rows=results, nativeExecutions=0, scientificClosure=False)
    print(save(output / "riepilogo.json", report))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:4]), sys.argv[4])
