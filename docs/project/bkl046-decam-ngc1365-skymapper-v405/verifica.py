from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import file_digest, sha256
from io import BytesIO
import json
from math import isclose, isfinite, log10, sqrt
from pathlib import Path
from statistics import median
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).parent
PLAN = "d7fb253763a6dbfd2bf51676f1c88511516c9c8f35b43e6e5f4a41a349ae21dd"
ARCHIVE = Path("U:/coordinatore-r4-bkl046")
FOLDERS = {"g": ARCHIVE / "BKL046-DECam-NGC1365-FITS-v404",
           "r": ARCHIVE / "BKL046-DECam-controlli-indipendenti-FITS-v1"}
BANDS = ("g", "r")
CCDS = ("N4", "N12", "S4", "S12")
MARGIN = 24
sys.path.insert(0, str(HERE.parent / "BKL046-ACS-WFC-runtime-7.2.0"))
import numpy as np
from astropy.io import fits
from astropy.io.votable import parse
from astropy.wcs import WCS


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def parsed(path, expected):
    return json.loads(checked(path, expected))


def save(file, content):
    with file.open("xb") as stream:
        stream.write(content)


def geometry(header):
    ny, nx = header["NAXIS2"], header["NAXIS1"]
    wcs = WCS(header).celestial
    x = np.linspace(MARGIN, nx - 1 - MARGIN, 17)
    y = np.linspace(MARGIN, ny - 1 - MARGIN, 17)
    edge = wcs.all_pix2world(np.c_[np.r_[x, x, np.repeat(x[0], 17), np.repeat(x[-1], 17)],
                                  np.r_[np.repeat(y[0], 17), np.repeat(y[-1], 17), y, y]], 0)
    assert np.isfinite(edge).all() and np.ptp(edge[:, 0]) < 2
    return wcs, (ny, nx), edge.min(axis=0), edge.max(axis=0)


def catalogue(ccd, lo, hi, capture):
    ra0, dec0 = lo
    ra1, dec1 = hi
    assert ra0 < ra1 and dec0 < dec1
    columns = ("object_id,raj2000,dej2000,gaia_dr3_id1,gaia_dr3_dist1,self_dist1,"
               "g_psf,e_g_psf,g_flags,g_nimaflags,g_ngood,r_psf,e_r_psf,r_flags,r_nimaflags,r_ngood,flags_psf,class_star")
    query = (f"SELECT TOP 160 {columns} FROM dr4.master WHERE "
             f"raj2000 BETWEEN {ra0:.8f} AND {ra1:.8f} AND dej2000 BETWEEN {dec0:.8f} AND {dec1:.8f} "
             "AND g_psf>15.8 AND g_psf<22 AND r_psf>15.8 AND r_psf<22 "
             "AND e_g_psf>0 AND e_g_psf<=0.05 AND e_r_psf>0 AND e_r_psf<=0.05 "
             "AND g_flags BETWEEN 0 AND 3 AND r_flags BETWEEN 0 AND 3 AND g_nimaflags=0 AND r_nimaflags=0 "
             "AND g_ngood>=2 AND r_ngood>=2 AND class_star>=0.9 AND gaia_dr3_id1>0 "
             "AND gaia_dr3_dist1 BETWEEN 0 AND 1 AND self_dist1>=8 ORDER BY g_psf,object_id")
    qfile = HERE / (ccd + ".adql")
    rfile = HERE / (ccd + ".vot")
    query_bytes = (query + "\n").encode()
    if capture and not qfile.exists():
        save(qfile, query_bytes)
    assert qfile.read_bytes() == query_bytes
    if capture and not rfile.exists():
        payload = urlencode(dict(REQUEST="doQuery", LANG="ADQL", FORMAT="votable", MAXREC=200, QUERY=query)).encode()
        request = Request("https://api.skymapper.nci.org.au/public/tap/sync/", data=payload,
                          headers={"User-Agent": "DigitalStarGate/BKL046"})
        with urlopen(request, timeout=40) as reply:
            body = reply.read(2000001)
        assert len(body) <= 2000000
        save(rfile, body)
    body = rfile.read_bytes()
    result = parse(BytesIO(body))
    assert {info.value for resource in result.resources for info in resource.infos
            if info.name == "QUERY_STATUS"} == {"OK"}
    table = result.get_first_table().to_table()
    assert set(table.colnames) == set(columns.split(",")) and len(table) <= 160
    candidates = []
    for row in table:
        if any(np.ma.is_masked(row[k]) for k in table.colnames) or int(row["flags_psf"]) & 12:
            continue
        candidates.append({"id": str(int(row["gaia_dr3_id1"])), "objectId": str(row["object_id"]),
                           "ra": float(row["raj2000"]), "dec": float(row["dej2000"]),
                           "g": float(row["g_psf"]), "r": float(row["r_psf"])})
    evidence = {"rows": len(table), "querySha256": sha256(query_bytes).hexdigest(),
                "replySha256": sha256(body).hexdigest()}
    return evidence, candidates


def rate(header):
    normalized = header["MAGZERO"] - 2.5 * log10(header["EXPTIME"])
    assert abs(normalized - header["MAGZPT"]) < .001
    return normalized


def rms(values):
    return sqrt(sum(value * value for value in values) / len(values))


def shifts(offsets):
    return {**offsets, "pairedColor": offsets["g"] - offsets["r"]}


def main(mode, output):
    assert mode in ("capture", "replay")
    plan = parsed(HERE / "protocollo.json", PLAN)
    root = HERE.parent
    inputs = parsed(root / "BKL046-DECam-NGC1365-FITS-v404/riscontro.json", plan["targetFits"])["rows"]
    calibration = parsed(root / "BKL046-DECam-SkyMapper-coorte-estesa-v400/riscontro.json", plan["donorCalibration"])
    donor_metadata = parsed(root / "BKL046-DECam-normalizzazione-v396/riscontro.json", plan["donorHeaders"])
    donor_metadata = {str(item["bands"]["g"]["EXPNUM"]): item for item in donor_metadata["headers"]}
    module_file = root / "BKL046-DECam-cromatico-g-r-v325/misura.py"
    aperture = parsed(module_file.with_name("protocollo.json"), plan["aperturePlan"])
    module = {"__name__": "v325_measurement", "__file__": str(module_file)}
    exec(compile(checked(module_file, plan["apertureCode"]), str(module_file), "exec"), module)
    donors = {}
    excluded = set()
    for field in calibration["fields"]:
        name = field["field"]
        excluded.update(field["qualified"])
        assert all(donor_metadata[key]["field"] == name for key in field["exposures"])
        for exp in field["exposures"].values():
            assert exp["status"] == "DESCRIPTIVE"
            for band in BANDS:
                assert exp["offsets"][band] == median(s[band] for s in exp["calibrationSources"].values())
        donors[name] = {band: {
            "offset": median(item["offsets"][band] for item in field["exposures"].values()),
            "integrated": median(donor_metadata[key]["bands"][band]["MAGZERO"] for key in field["exposures"]),
            "rate": median(rate(donor_metadata[key]["bands"][band]) for key in field["exposures"])}
            for band in BANDS}
    assert sorted(donors) == ["NGC1291", "NGC253"]

    with ExitStack() as stack:
        frames = {}
        for i, pair in enumerate(inputs):
            for band in BANDS:
                images = {}
                for kind in ("sci", "dq"):
                    record = pair[band][kind]
                    path = FOLDERS[band] / record["file"]
                    with path.open("rb") as stream:
                        assert file_digest(stream, "sha256").hexdigest() == record["sha256"]
                    images[kind] = stack.enter_context(fits.open(path, memmap=False))
                    assert all(images[kind][0].header[prop] == value for prop, value in record["identity"].items())
                frames[i, band] = images
        footprints = {ccd: {key: geometry(pair["sci"][ccd].header) for key, pair in frames.items()}
                      for ccd in CCDS}
        bounds = {ccd: (np.max([v[2] for v in group.values()], axis=0),
                        np.min([v[3] for v in group.values()], axis=0)) for ccd, group in footprints.items()}
        with ThreadPoolExecutor(max_workers=2) as pool:
            lists = dict(zip(CCDS, pool.map(lambda c: catalogue(c, *bounds[c], mode == "capture"), CCDS), strict=True))
        sid_count = Counter(star["id"] for _, stars in lists.values() for star in stars)
        oid_count = Counter(star["objectId"] for _, stars in lists.values() for star in stars)
        accepted = {}
        cohorts = {}
        for ccd, (report, candidates) in lists.items():
            stars = [s for s in candidates if sid_count[s["id"]] == oid_count[s["objectId"]] == 1
                     and s["id"] not in excluded]
            visits = {}
            for key, images in frames.items():
                i, band = key
                detector = images["sci"][ccd]
                wcs, (ny, nx), _, _ = footprints[ccd][key]
                sat = min(detector.header[x] for x in ("SATURATA", "SATURATB"))
                frame = (detector.data, images["dq"][ccd].data, sat, {})
                metadata = inputs[i][band]["sci"]["ccd"][ccd]["calibration"]
                assert detector.header.get("MAGZERO", images["sci"][0].header.get("MAGZERO")) == metadata["MAGZERO"]
                reference = {"EXPTIME": inputs[i][band]["sci"]["identity"]["EXPTIME"], **metadata}
                positions = wcs.all_world2pix([[s["ra"], s["dec"]] for s in stars], 0) if stars else ()
                values = {}
                for star, pos in zip(stars, positions, strict=True):
                    x, y = pos
                    if not (np.isfinite(pos).all() and MARGIN <= x < nx - MARGIN and MARGIN <= y < ny - MARGIN):
                        continue
                    estimates, _ = module["evaluate"](frame, pos, aperture)
                    inst = estimates.get("fixed-0", {}).get("instrumentalMag5")
                    if inst is not None:
                        raw = inst + reference["MAGZERO"] - star[band]
                        assert isfinite(raw)
                        values[star["id"]] = {
                            "raw": raw, "transfer": {field: {
                                "plain": source[band]["offset"],
                                "rate": source[band]["offset"] + rate(reference) - source[band]["rate"],
                                "integrated": source[band]["offset"] + reference["MAGZERO"] - source[band]["integrated"]}
                                for field, source in donors.items()}}
                visits[key] = values
            qualified = set.intersection(*(set(values) for values in visits.values()))
            cohorts[ccd] = {**report, "catalogueQualified": len(stars), "measuredAllVisits": len(qualified)}
            for star in stars:
                sid = star["id"]
                if sid in qualified:
                    accepted[sid] = {"ccd": ccd, "objectId": star["objectId"],
                                     "measurements": [{band: visits[i, band][sid] for band in BANDS}
                                                      for i in range(len(inputs))]}

    rows = []
    if len(accepted) >= 3:
        for i, pair in enumerate(inputs):
            visits = [star["measurements"][i] for star in accepted.values()]
            raw = {band: [] for band in (*BANDS, "pairedColor")}
            adjusted = {donor: {method: {band: [] for band in raw}
                                for method in ("plain", "rate", "integrated")} for donor in donors}
            for data in visits:
                original = shifts({band: data[band]["raw"] for band in BANDS})
                for band in raw:
                    raw[band].append(original[band])
                for field, methods in adjusted.items():
                    for method, bands in methods.items():
                        offsets = shifts({band: data[band]["transfer"][field][method] for band in BANDS})
                        for band in bands:
                            bands[band].append(original[band] - offsets[band])
            raw_rms = {band: rms(values) for band, values in raw.items()}
            rows.append({"exposures": {band: pair[band]["sci"]["identity"]["EXPNUM"] for band in BANDS},
                         "rawRms": raw_rms, "transferRms": {
                             field: {method: {band: rms(values) for band, values in bands.items()}
                                     for method, bands in methods.items()} for field, methods in adjusted.items()}})
    criteria = {field: {method: bool(rows) and all(
        row["transferRms"][field][method][band] < baseline for row in rows
        for band, baseline in row["rawRms"].items()) for method in ("plain", "rate", "integrated")}
        for field in donors}
    result = {"schema": "BKL046_NGC1365_EXTERNAL_PHOTOMETRY_RESULT_V1", "planSha256": PLAN,
              "nativeStarted": False, "scientificClosures": 0, "cohorts": cohorts, "stars": accepted,
              "donors": donors, "rows": rows, "allVisitRmsImprovement": criteria}
    save(Path(output), (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n").encode())
    print(json.dumps({"cohorts": cohorts, "qualified": len(accepted), "allVisitRmsImprovement": criteria}), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
