"""Reproduce the catalogue comparison and the archive provenance checks."""
import ast
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
from urllib.parse import parse_qs, urlsplit


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_catalog(path, pin):
    assert digest(path) == pin["sha"]
    with path.open(encoding="utf-8-sig", newline="") as stream:
        count = int(next(stream).split(":")[1])
        rows = {}
        for row in csv.DictReader(stream):
            key = int(row["source_id"])
            assert key == int(row["objID"]) and key not in rows
            assert row["epoch"] == pin["epoch"] and row["ref_epoch"] == "2016"
            ra, dec = float(row["ra"]), float(row["dec"])
            assert 0 <= ra < 360 and -90 <= dec <= 90
            pm = tuple(float(row[k]) if row[k].strip() else None for k in ("pmra", "pmdec"))
            rows[key] = (ra, dec, pm)
    assert len(rows) == count
    return rows


def distribution(values):
    return dict(median=statistics.median(values),
                p90=statistics.quantiles(values, n=10, method="inclusive")[-1],
                maximum=max(values))


def compare(first, second, reference, dt):
    shifts, residuals, no_pm = [], [], []
    for key in sorted(reference):
        ra0, dec0, _ = first[key]
        ra1, dec1, _ = second[key]
        _, declination, motion = reference[key]
        observed = ((ra1 - ra0) * math.cos(math.radians(declination)) * 3600000,
                    (dec1 - dec0) * 3600000)
        shift = math.hypot(*observed)
        if None in motion:
            no_pm.append(shift)
        else:
            shifts.append(shift)
            expected = tuple(x * dt for x in motion)
            residuals.append(math.dist(observed, expected))
    return dict(deltaYears=dt, rowsWithMotion=len(shifts), rowsWithoutMotion=len(no_pm),
                shiftMas=distribution(shifts), residualFromLinearMotionMas=distribution(residuals),
                maxShiftWithoutMotionMas=max(no_pm))


def inspect_source(root, pins):
    bodies = {}
    for name, expected in pins.items():
        path = root / name
        assert digest(path) == expected
        bodies[name] = path.read_text(encoding="utf-8")
    checks = [("runastrodriz.py", "perform_align", {"num_sources", "update_hdr_wcs"}),
              ("align.py", "generate_astrometric_catalog", {"catalog", "output"}),
              ("align.py", "create_astrometric_catalog", {None})]
    lines = {}
    for file, name, required in checks:
        calls = [node for node in ast.walk(ast.parse(bodies[file])) if isinstance(node, ast.Call)
                 and (getattr(node.func, "id", None) == name or getattr(node.func, "attr", None) == name)]
        call, = [node for node in calls if required <= {kw.arg for kw in node.keywords}]
        assert "user_epoch" not in {kw.arg for kw in call.keywords}
        lines[name] = call.lineno
    helper = bodies["astrometric_utils.py"]
    for needle in ("user_epoch='match'", "Time(fits.getval(inputs[0], 'date-obs')).decimalyear",
                   "&EPOCH={:.3f}", "Problem accessing catalog service - getting catalog using:"):
        position, *_ = [i for i, line in enumerate(helper.splitlines(), 1) if needle in line]
        lines[needle] = position
    return lines


def inspect_archive(root, exposure, flc, pin, observation, fits, Time):
    trailer = root / (exposure + "_trl.fits")
    assert digest(trailer) == pin["trailer"] and digest(flc) == pin["flc"]
    assert observation["status"] == 200 and digest(root / observation["file"]) == observation["sha256"]
    with fits.open(trailer, memmap=False) as handle:
        lines = [line.strip() for line in handle["TRL"].data["TEXT_FILE"]]
        version = [line for line in lines if "Drizzlepac Processing Version" in line]
        assert version and all("3.11.0" in line for line in version)
        url_line, = [line for line in lines if "CatalogSearch.aspx" in line]
        assert url_line.endswith("&E")
        query = parse_qs(url_line.split("?", 1)[1])
        assert query["CAT"] == ["GAIAeDR3"] and "EPOCH" not in query
        assert any(f"Successfully aligned {exposure}_flc.fits to GAIAeDR3" in line for line in lines)
        warnings = sum("Problem accessing catalog service" in line for line in lines)
    with fits.open(flc) as handle:
        header = handle[0].header
        date = header["DATE-OBS"]
        epoch = f"{Time(date).decimalyear:.3f}"
        assert date == pin["date"] and epoch == pin["epoch"]
        chips = [ext.header["WCSNAME"] for ext in handle if ext.name == "SCI"]
        assert len(chips) == 2 and all("GAIAeDR3" in chip for chip in chips)
        return dict(dateObs=date, nominalEpochFromTaggedSource=epoch, trailerLines=len(lines),
                    catalogue="GAIAeDR3", trailerQueryLine=lines.index(url_line) + 1,
                    queryVisible={k: v[0] for k, v in query.items()},
                    completeEpochParameterVisible=False, fallbackWarnings=warnings, wcsNames=chips)


def main():
    root, flc_early, flc_late, packages, output = map(Path, sys.argv[1:])
    sys.path.insert(0, str(packages))
    from astropy.io import fits
    from astropy.time import Time

    protocol_path = root / "protocollo.json"
    protocol = json.loads(protocol_path.read_bytes())
    archive_receipts = json.loads((root / "acquisition.json").read_bytes())
    service = json.loads((root / "test-servizio.json").read_bytes())
    upstream = inspect_source(root, protocol["upstreamFiles"])
    products = {}
    for exposure, flc in zip(protocol["products"], (flc_early, flc_late), strict=True):
        pin = protocol["products"][exposure]
        data = archive_receipts[exposure]
        receipt = data["trailers"][exposure + "_trl.fits"]
        assert receipt["sha256"] == pin["trailer"] and receipt["status"] == 200
        products[exposure] = inspect_archive(root, exposure, flc, pin, data["metadata"], fits, Time)

    catalogs, cones = {}, []
    for key, pin in protocol["catalogs"].items():
        receipt = service["catalogo-" + key]
        url = urlsplit(receipt["url"])
        query = parse_qs(url.query)
        assert url.scheme == "https" and url.hostname == "gsss.stsci.edu"
        assert url.path == "/webservices/vo/CatalogSearch.aspx"
        assert query.pop("EPOCH", []) == ([] if key == "default" else [pin["epoch"]])
        assert query["CAT"] == ["GAIAeDR3"] and query["MINDET"] == ["5"]
        cones.append(query)
        path = root / receipt["file"]
        assert receipt["status"] == 200 and receipt["sha256"] == pin["sha"]
        assert receipt["bytes"] == path.stat().st_size
        catalogs[key] = check_catalog(path, pin)
    assert cones[0] == cones[1] == cones[2]
    default = catalogs["default"]
    for rows in catalogs.values():
        assert rows.keys() == default.keys()
        assert all(rows[key][2] == default[key][2] for key in default)
    pairs = {}
    for a, b in (("default", "2009"), ("default", "2026"), ("2009", "2026")):
        dt = round(float(protocol["catalogs"][b]["epoch"]) - float(protocol["catalogs"][a]["epoch"]), 3)
        pairs[f"{a}:{b}"] = compare(catalogs[a], catalogs[b], default, dt)
    report = dict(schema=protocol["schema"], protocolSha256=digest(protocol_path),
                  products=products, upstreamLines=upstream, commonSources=len(default),
                  comparisons=pairs, historicalCatalogueRecovered=False,
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps(pairs, sort_keys=True))


if __name__ == "__main__":
    main()
