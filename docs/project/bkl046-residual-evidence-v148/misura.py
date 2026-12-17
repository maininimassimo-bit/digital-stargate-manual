"""Replay the catalogue column mapping and compare archived WCS solutions."""
import ast
from collections import defaultdict
import csv
from hashlib import file_digest, sha256
import io
import json
import logging
from pathlib import Path
import sys
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit
import warnings


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def checked(path, expected):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected, path
    return raw


def source_subset(raw, functions, assignments):
    module = ast.parse(raw)
    body = []
    for node in module.body:
        if isinstance(node, ast.FunctionDef) and node.name in functions:
            body.append(node)
        elif isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id in assignments for t in node.targets
        ):
            body.append(node)
    assert len(body) == len(functions) + len(assignments)
    return compile(ast.Module(body=body, type_ignores=[]), "drizzlepac-pinned-source", "exec")


def catalog_replay(previous, basis, protocol, Table, Time, Column, np):
    raw = checked(previous / "astrometric_utils.py", basis["upstreamFiles"]["astrometric_utils.py"])
    fit_raw = checked(previous / "align_utils.py", protocol["alignUtilsSha256"])
    fit_module = ast.parse(fit_raw)
    fit, = (node for node in fit_module.body
            if isinstance(node, ast.FunctionDef) and node.name == "interpret_fit_rms")
    reads = {}
    for key in ("RA", "DEC"):
        expression = f"reference_catalog[ref_idx]['{key}'][fitmask]"
        expected = ast.dump(ast.parse(expression, mode="eval").body)
        match, = [n for n in ast.walk(fit) if isinstance(n, ast.Subscript) and ast.dump(n) == expected]
        reads[key] = match.lineno

    def replay(key, payload, error_first=False):
        urls = []
        expected = basis["catalogs"][key]["epoch"]
        service = json.loads((previous / "test-servizio.json").read_bytes())
        fixed = parse_qs(urlsplit(service["catalogo-default"]["url"]).query)

        def get(url, headers):
            assert headers == {"Content-Type": "text/csv"}
            parts = urlsplit(url)
            assert parts.scheme == "https" and parts.hostname == "gsss.stsci.edu"
            query = parse_qs(parts.query)
            epoch = query.pop("EPOCH", [])
            assert query == fixed
            urls.append(epoch[0] if epoch else None)
            if error_first and len(urls) == 1:
                return SimpleNamespace(content=b"Error replay fixture\r\n")
            return SimpleNamespace(content=payload)

        scope = dict(Table=Table, Time=Time, Column=Column, np=np, log=logging.getLogger("catalog-replay"),
                     SERVICELOCATION="https://gsss.stsci.edu/webservices",
                     requests=SimpleNamespace(get=get))
        functions = ("get_catalog", "rename_colname", "convert_astrometric_table")
        exec(source_subset(raw, functions, ("SUPPORTED_CATALOGS",)), scope)
        received = scope["get_catalog"](float(fixed["RA"][0]), float(fixed["DEC"][0]),
                                        sr=float(fixed["SR"][0]), epoch=float(expected) if key != "default" else None,
                                        catalog="GAIAeDR3")
        assert received is not None
        reference = list(csv.DictReader(payload.decode("utf-8-sig").splitlines()[1:]))
        mapped = scope["convert_astrometric_table"](received, "GAIAeDR3")["RA", "DEC", "mag", "objID"]
        assert len(mapped) == len(reference)
        comparisons = [int(row["objID"]) == int(origin["source_id"]) and
                       float(row["RA"]) == float(origin["ra"]) and float(row["DEC"]) == float(origin["dec"])
                       for row, origin in zip(mapped, reference, strict=True)]
        assert all(comparisons)
        return dict(requestedEpochs=urls, fitColumnsEqualInputRows=len(mapped),
                    exampleRADEC=[float(mapped[0][k]) for k in ("RA", "DEC")])

    results = {}
    for key, value in basis["catalogs"].items():
        payload = checked(previous / ("catalogo-" + key + ".csv"), value["sha"])
        results[key] = replay(key, payload)
    default_payload = checked(previous / "catalogo-default.csv", basis["catalogs"]["default"]["sha"])
    results["simulatedError"] = replay("2026", default_payload, error_first=True)
    assert results["simulatedError"]["requestedEpochs"] == ["2026.696", None]
    assert results["simulatedError"]["exampleRADEC"] == results["default"]["exampleRADEC"]
    return dict(fitCoordinateReads=reads, replay=results, historicalPayloadRecovered=False)


def trailer_evidence(lines, observation):
    success, = [i for i, line in enumerate(lines) if
                f"Successfully aligned {observation}_flc.fits to GAIAeDR3" in line]
    url, = [i for i, line in enumerate(lines) if "CatalogSearch.aspx" in line]
    assert url < success and lines[url].endswith("&E")
    candidates = [int(line.split("XMATCHES:")[1].strip()) for line in lines[url:success] if "XMATCHES:" in line]
    assert len(candidates) == 2 and len(set(candidates)) == 1
    rms = sorted({float(line.split(":")[-1]) for line in lines[url:success] if "FIT_RMS :" in line})
    return dict(queryLine=url + 1, successLine=success + 1, xmatches=candidates, fitRmsMas=rms,
                fallbackWarningsInSegment=sum("Problem accessing catalog service" in s for s in lines[url:success]))


def compare_wcs(np, current, candidate, size, grid):
    x = np.linspace(grid["borderPx"], size[1] - 1 - grid["borderPx"], grid["x"])
    y = np.linspace(grid["borderPx"], size[0] - 1 - grid["borderPx"], grid["y"])
    coords = np.column_stack([axis.ravel() for axis in np.meshgrid(x, y)])
    world = candidate.pixel_to_world_values(*coords.T)
    inverse = dict(tolerance=1e-9, maxiter=75)
    projected = current.all_world2pix(np.column_stack(world), 0, **inverse)
    delta = projected - coords
    self_world = current.pixel_to_world_values(*coords.T)
    self_inverse = current.all_world2pix(np.column_stack(self_world), 0, **inverse)
    norm = np.linalg.norm(delta, axis=1)
    assert np.isfinite(norm).all()
    return dict(samples=len(norm), medianPx=float(np.median(norm)), p90Px=float(np.quantile(norm, .9)),
                maxPx=float(norm.max()), medianVectorPx=np.median(delta, axis=0).tolist(),
                currentSelfRoundtripMaxPx=float(np.linalg.norm(self_inverse - coords, axis=1).max()))


def file_evidence(path, trailer, observation, fits, WCS, np, grid):
    with fits.open(trailer) as data:
        log = trailer_evidence([s.strip() for s in data["TRL"].data["TEXT_FILE"]], observation)
    with fits.open(path) as data:
        science = {ext.ver: ext for ext in data if ext.name == "SCI"}
        active = {}
        for version, ext in science.items():
            info = ext.header
            assert info["WCSNAME"] == "IDC_2731450pi-FIT_IMG_GAIAeDR3"
            assert info["NMATCHES"] == log["xmatches"][0]
            active[version] = dict(hdrname=info["HDRNAME"], nMatches=info["NMATCHES"])
        assert set(science) == {1, 2}
        catalog_solutions = []
        for hdu in (ext for ext in data if ext.name == "HDRLET" and "GAIAeDR3" in ext.header["WCSNAME"]):
            image = hdu.data.tobytes()
            with fits.open(io.BytesIO(image)) as headerlet:
                metadata = headerlet[0].header
                assert metadata["WCSNAME"] == hdu.header["WCSNAME"]
                assert metadata["HDRNAME"] == hdu.header["HDRNAME"]
                by_chip = {}
                for ext in (part for part in headerlet if part.name == "SIPWCS"):
                    version = ext.header["TG_EVER"]
                    assert ext.header["TG_ENAME"] == "SCI" and version not in by_chip
                    active_wcs = WCS(science[version].header, data).celestial
                    other = WCS(ext.header, headerlet).celestial
                    assert active_wcs.sip is not None and other.sip is not None
                    assert all(x is not None for w in (active_wcs, other)
                               for x in (w.cpdis1, w.cpdis2, w.det2im1, w.det2im2))
                    result = compare_wcs(np, active_wcs, other, science[version].shape, grid)
                    by_chip[version] = result
                assert set(by_chip) == {1, 2}
                catalog_solutions.append(dict(
                    index=hdu.ver, sha256=sha256(image).hexdigest(), date=metadata["DATE"],
                    name=metadata["WCSNAME"], hdrname=metadata["HDRNAME"], nMatches=metadata["NMATCH"],
                    method=metadata["FITMETH"], fitRmsMas=metadata["FIT_RMS"],
                    sameLabelAsPrimary=all(x["hdrname"] == metadata["HDRNAME"] for x in active.values()),
                    comparedToActive=by_chip))
        core_comparison = {}
        if observation == "iabj02a6q":
            names = ("CRPIX1", "CRPIX2", "CRVAL1", "CRVAL2",
                     "CD1_1", "CD1_2", "CD2_1", "CD2_2")
            absolute, = (row for row in catalog_solutions if row["sameLabelAsPrimary"])
            hsc, = (ext for ext in data if ext.name == "HDRLET" and
                    ext.header["WCSNAME"] == "IDC_2731450pi-HSC30")
            with fits.open(io.BytesIO(hsc.data.tobytes())) as hsc_hdu, fits.open(
                io.BytesIO(data["HDRLET", absolute["index"]].data.tobytes())
            ) as gaia_hdu:
                for version, ext in science.items():
                    gaia_core = [gaia_hdu["SIPWCS", version].header[key] for key in names]
                    hsc_core = [hsc_hdu["SIPWCS", version].header[key] for key in names]
                    core_comparison[version] = dict(
                        embeddedGaiaCoreEqualsPrimary=gaia_core == [ext.header[key] for key in names],
                        embeddedGaiaCoreEqualsHSC30=gaia_core == hsc_core,
                        embeddedGaiaCoreEqualsAlternateB=gaia_core == [ext.header[key + "B"] for key in names])
        corr = data["WCSCORR"]
        by_name = defaultdict(list)
        for row in corr.data:
            name = row["WCS_ID"].strip()
            if name:
                by_name[name].append(int(row["EXTVER"]))
        return dict(processingDate=data[0].header["DATE"], active=active, trailer=log,
                    gaiaHeaderlets=catalog_solutions, coreComparison=core_comparison, wcsCorrKeys=dict(by_name))


def main():
    root, v146, v147, volume, packages, output = map(Path, sys.argv[1:])
    sys.path.insert(0, str(packages))
    import astropy
    from astropy.io import fits
    from astropy.table import Column, Table
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning, WCS
    import numpy as np

    assert (astropy.__version__, np.__version__) == ("7.2.0", "2.3.5")
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    protocol_path = root / "protocollo.json"
    protocol = json.loads(protocol_path.read_bytes())
    basis = json.loads(checked(v146 / "protocollo.json", protocol["v146ProtocolSha256"]))
    provenance = json.loads(checked(v147 / "protocollo.json", protocol["v147ProtocolSha256"]))
    checked(v147 / "riepilogo.json", protocol["v147ReportSha256"])
    exposures = {}
    for observation, pin in basis["products"].items():
        path = volume / provenance["exposures"][observation]["folder"] / "source" / (observation + "_flc.fits")
        trailer = v146 / (observation + "_trl.fits")
        assert digest(path) == pin["flc"] and digest(trailer) == pin["trailer"]
        exposures[observation] = file_evidence(path, trailer, observation, fits, WCS, np, protocol["grid"])
    report = dict(schema=protocol["schema"], protocolSha256=digest(protocol_path),
                  exposures=exposures, catalogue=catalog_replay(v146, basis, protocol, Table, Time, Column, np),
                  scientificClosures=0, nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
