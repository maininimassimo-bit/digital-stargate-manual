from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).parent
ROOT = HERE.parent
OUTPUT = Path("U:/coordinatore-r4-bkl046/BKL046-DECam-NGC5128-FITS-v409")
PLAN = "6d8c08739db6bba68bd66a632d29bbaa503db5f6e37edd4283942ce0ae1eb31f"
HDU_RESULT = "a43a6a351e09f509e24354bd7f31b96b617df0f369f12c1082986bdf4ca41fcb"
ACQUIRE = "143458be18e54d76f8c6a085190264a6fdc54e46dcd7bff22e0119b13c7e717e"
PHOTOMETRY = "78ec899d9374229d27d1751005b90c1f98fdbfe06a370800306a82118a60d77d"
APERTURE = "841ca22b9089f15b90ff74c48131f96e81363bdd13e990740c327a0dd992dd5f"
APERTURE_PLAN = "7a84f28504dfece7e64fcbc84c6aab64904a64d7b62342b10f68241f298b560b"
BANDS = ("g", "r")


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def load(path, expected):
    return json.loads(checked(path, expected))


def functions(path, expected):
    scope = {"__file__": str(HERE / path.name), "__name__": "pinned_dependency"}
    exec(compile(checked(path, expected), str(path), "exec"), scope)
    return scope


def main(mode, destination):
    assert mode in ("capture", "replay")
    previous = HERE
    plan = load(previous / "protocollo.json", PLAN)
    source = load(previous / "riscontro-hdu.json", HDU_RESULT)
    assert source["planSha256"] == PLAN and source["field"] == "NGC5128"
    assert source["detectorCriterionSatisfied"] and set(source["indexed"]) == set(plan["detectors"])
    pipeline = functions(ROOT / "BKL046-DECam-NGC1365-FITS-v404/acquisisci.py", ACQUIRE)
    lib = functions(ROOT / "BKL046-DECam-NGC1365-SkyMapper-v405/verifica.py", PHOTOMETRY)
    base = ROOT / "BKL046-DECam-cromatico-g-r-v325"
    apron = load(base / "protocollo.json", APERTURE_PLAN)
    evaluate = functions(base / "misura.py", APERTURE)["evaluate"]
    np, fits = lib["np"], lib["fits"]
    rate, rms = lib["rate"], lib["rms"]
    calibr = load(ROOT / "BKL046-DECam-SkyMapper-coorte-estesa-v400/riscontro.json", plan["donorCalibrationSha256"])
    old_header = load(ROOT / "BKL046-DECam-normalizzazione-v396/riscontro.json", plan["donorHeadersSha256"])
    headers = {str(record["bands"]["g"]["EXPNUM"]): record for record in old_header["headers"]}
    donors = {}
    excluded = set()
    for field in calibr["fields"]:
        name = field["field"]
        excluded.update(field["qualified"])
        pairs = field["exposures"]
        assert all(headers[exp]["field"] == name for exp in pairs)
        assert all(row["status"] == "DESCRIPTIVE" and row["offsets"]["g"] ==
                   median(star["g"] for star in row["calibrationSources"].values()) for row in pairs.values())
        donors[name] = {"gMedianRate": median(rate(headers[exp]["bands"]["g"]) for exp in pairs),
                        "gMedianOffset": median(row["offsets"]["g"] for row in pairs.values())}
    assert sorted(donors) == ["NGC1291", "NGC253"]

    OUTPUT.mkdir(exist_ok=True)
    inputs = {}

    def fetch(item):
        band, kind = item
        name = source["pair"][band + "Visit"]
        record = source["exact" + band.upper()][kind]
        assert record["exposure"] == source["pair"]["exptime"] and record["proposal"] == source["pair"]["programme"]
        ccds = {ccd: index[band][kind] for ccd, index in source["indexed"].items()}
        indices = [0] + sorted(1 + int(ccd["hdu_idx"]) for ccd in ccds.values())
        path = OUTPUT / f"{name}-{kind}.fits"
        uri = "https://astroarchive.noirlab.edu/api/retrieve/" + record["md5sum"] + "/?hdus=" + ",".join(map(str, indices))
        if mode == "capture" and not path.exists():
            pipeline["acquire"](path, uri)
        print(band, kind, path.stat().st_size, flush=True)
        return item, path, record, ccds, indices

    with ThreadPoolExecutor(max_workers=2) as pool:
        fetched = list(pool.map(fetch, [(band, kind) for band in BANDS for kind in ("sci", "dq")]))

    if mode == "replay":
        capture_path = HERE / "riscontro.json"
        previous_raw = capture_path.read_bytes()
        recorded = json.loads(previous_raw)
        assert recorded["planSha256"] == PLAN and recorded["hduSha256"] == HDU_RESULT
    with ExitStack() as stack:
        frames = {}
        for (band, kind), path, record, ccds, indices in fetched:
            digest = pipeline["digest"](path)
            if mode == "replay":
                assert recorded["inputs"][band+"-"+kind]["sha256"] == digest
            image = stack.enter_context(fits.open(path, lazy_load_hdus=False, memmap=False))
            assert 0 < path.stat().st_size <= pipeline["CAP"] and path.stat().st_size % 2880 == 0
            assert len(image) == 1 + len(ccds) and {ext.name for ext in image[1:]} == ccds.keys()
            identity = {key: image[0].header[key] for key in pipeline["IDENTITY"]}
            assert identity["EXPTIME"] == record["exposure"] and identity["FILTER"] == record["ifilter"]
            assert identity["PROCTYPE"].lower() == "instcal"
            fits_checks = {}
            for ccd, expected in ccds.items():
                header = image[ccd].header
                assert all(expected[key] == header[key] for key in ("CCDNUM", "NAXIS1", "NAXIS2"))
                for key, method in (("CHECKSUM", image[ccd].verify_checksum), ("DATASUM", image[ccd].verify_datasum)):
                    if key in header:
                        assert method() == 1
                fits_checks[ccd] = [key for key in ("CHECKSUM", "DATASUM") if key in header]
            inputs[band+"-"+kind] = {"file": path.name, "archiveMd5": record["md5sum"], "requestedHdus": indices,
                                    "sha256": digest, "bytes": path.stat().st_size,
                                    "identity": identity, "presentChecksVerified": fits_checks}
            frames[band, kind] = image
        assert all(inputs[band+"-sci"]["identity"] == inputs[band+"-dq"]["identity"] for band in BANDS)
        assert inputs["g-sci"]["identity"]["EXPNUM"] != inputs["r-sci"]["identity"]["EXPNUM"]
        footprints = {ccd: {band: lib["geometry"](frames[band, "sci"][ccd].header) for band in BANDS}
                      for ccd in plan["detectors"]}
        bounds = {ccd: (np.max([entry[2] for entry in by_band.values()], axis=0),
                        np.min([entry[3] for entry in by_band.values()], axis=0)) for ccd, by_band in footprints.items()}
        fractions = {ccd: float(np.prod(np.maximum(hi - lo, 0))) /
                     min(float(np.prod(item[3] - item[2])) for item in footprints[ccd].values())
                     for ccd, (lo, hi) in bounds.items()}
        geometric_pass = all(fraction >= .5 for fraction in fractions.values())
        overlapping = list(bounds) if geometric_pass else []
        with ThreadPoolExecutor(max_workers=2) as pool:
            lists = dict(zip(overlapping, pool.map(lambda ccd: lib["catalogue"](ccd, *bounds[ccd], mode == "capture"),
                                                   overlapping), strict=True))
        sid_count = Counter(star["id"] for _, stars in lists.values() for star in stars)
        oid_count = Counter(star["objectId"] for _, stars in lists.values() for star in stars)
        cohort = {ccd: {"status": "CCD_OVERLAP_GATE_FAILED", "boxIntersection": [edge.tolist() for edge in bounds[ccd]], "measuredPaired": 0} for ccd in bounds if ccd not in lists}
        accepted, bands_header = {}, {}
        for ccd, (reply, candidates) in lists.items():
            stars = [star for star in candidates if sid_count[star["id"]] == oid_count[star["objectId"]] == 1
                     and star["id"] not in excluded]
            values = {}
            bands_header[ccd] = {}
            for band in BANDS:
                image = frames[band, "sci"]
                detector = image[ccd]
                wcs, (ny, nx), _, _ = footprints[ccd][band]
                saturation = min(detector.header[key] for key in ("SATURATA", "SATURATB"))
                frame = (detector.data, frames[band, "dq"][ccd].data, saturation, {})
                metadata = {k: detector.header.get(k, image[0].header.get(k))
                            for k in ("MAGZERO", "MAGZPT", "PHOTREF", "BUNIT")}
                metadata["EXPTIME"] = inputs[band+"-sci"]["identity"]["EXPTIME"]
                bands_header[ccd][band] = metadata
                measured = {}
                points = wcs.all_world2pix([[s["ra"], s["dec"]] for s in stars], 0) if stars else ()
                for star, pos in zip(stars, points, strict=True):
                    x, y = pos
                    if not (np.isfinite(pos).all() and 24 <= x < nx - 24 and 24 <= y < ny - 24):
                        continue
                    assert np.max(np.abs(wcs.all_pix2world([pos], 0)[0] - np.array([star["ra"], star["dec"]]))) < 1e-5
                    estimates, _ = evaluate(frame, pos, apron)
                    aperture = estimates.get("fixed-0", {})
                    if "instrumentalMag5" in aperture:
                        raw = aperture["instrumentalMag5"] + metadata["MAGZERO"] - star[band]
                        assert isfinite(raw)
                        measured[star["id"]] = raw
                values[band] = measured
            usable = values["g"].keys() & values["r"].keys()
            cohort[ccd] = {**reply, "catalogueQualified": len(stars), "measuredPaired": len(usable)}
            for star in stars:
                sid = star["id"]
                if sid in usable:
                    accepted[sid] = {"ccd": ccd, "objectId": star["objectId"],
                                     "raw": {band: values[band][sid] for band in BANDS}}

    summary = {}
    if len(accepted) >= 3:
        raw = [lib["shifts"](star["raw"]) for star in accepted.values()]
        baseline = {band: rms([entry[band] for entry in raw]) for band in (*BANDS, "pairedColor")}
        summary["rawRms"] = baseline
        results = {}
        for name, donor in donors.items():
            adjusted = []
            offset_by_ccd = {ccd: donor["gMedianOffset"] + rate(meta["g"]) - donor["gMedianRate"]
                             for ccd, meta in bands_header.items()}
            for star in accepted.values():
                adjusted.append(lib["shifts"]({"g": star["raw"]["g"] - offset_by_ccd[star["ccd"]],
                                               "r": star["raw"]["r"]}))
            assert all(a["r"] == b["r"] for a, b in zip(adjusted, raw, strict=True))
            measured = {band: rms([entry[band] for entry in adjusted]) for band in baseline}
            results[name] = {"gOffsetByCcd": offset_by_ccd, "adjustedRms": measured, "rIdentical": True,
                             "passes": measured["g"] < baseline["g"] and measured["pairedColor"] < baseline["pairedColor"]}
        summary.update({"donors": results, "status": "DESCRIPTIVE", "passesBothDonors": all(r["passes"] for r in results.values())})
    else:
        status = "INSUFFICIENT_STARS" if overlapping else "CCD_OVERLAP_GATE_FAILED"
        summary.update({"status": status, "passesBothDonors": False})
    receipt = {"schema": "BKL046_NGC5128_G_ONLY_TRANSFER_RESULT_V1", "planSha256": PLAN, "hduSha256": HDU_RESULT,
               "inputs": inputs, "overlapBoxFractions": fractions, "headers": bands_header, "cohort": cohort, "stars": accepted,
               "summary": summary, "nativeStarted": False, "scientificClosures": 0}
    lib["save"](Path(destination), (json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + "\n").encode())
    print(json.dumps({"qualified": len(accepted), "summary": summary}), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
