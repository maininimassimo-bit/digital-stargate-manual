from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from math import isfinite
from pathlib import Path
import sys


HERE = Path(__file__).parent
PLAN = "81c53ef7731997052adb228f79d682907518f4dd9f1f73cd7ad76da666b5ec80"
FITS = Path(r"U:\coordinatore-r4-bkl046\BKL046-DECam-NGC7793-FITS-v437")
BANDS = ("g", "r")


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def parsed(path, expected):
    return json.loads(checked(path, expected))


def library(path, pin, virtual=None):
    ns = {"__file__": str(virtual or path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), ns)
    return ns


def evaluate_band(images, band, ccd, stars, geometry, evaluate, settings, np):
    image = images[band+"-sci"]
    detector = image[ccd]
    wcs, (ny, nx), _, _ = geometry(detector.header)
    sat = min(detector.header[bit] for bit in ("SATURATA", "SATURATB"))
    frame = (detector.data, images[band+"-dq"][ccd].data, sat, {})
    meta = {key: detector.header.get(key, image[0].header.get(key))
            for key in ("MAGZERO", "MAGZPT", "PHOTREF", "PHOTFLAG", "BUNIT")}
    meta["EXPTIME"] = image[0].header["EXPTIME"]
    values = {}
    points = wcs.all_world2pix([[s["ra"], s["dec"]] for s in stars], 0) if stars else ()
    within = 0
    for star, pos in zip(stars, points, strict=True):
        x, y = pos
        if not (np.isfinite(pos).all() and 24 <= x < nx-24 and 24 <= y < ny-24):
            continue
        assert np.max(np.abs(wcs.all_pix2world([pos], 0)[0] - np.array([star["ra"], star["dec"]]))) < 1e-5
        within += 1
        estimates, _ = evaluate(frame, pos, settings)
        aperture = estimates.get("fixed-0", {})
        if "instrumentalMag5" in aperture:
            residual = aperture["instrumentalMag5"] + meta["MAGZERO"] - star[band]
            assert isfinite(residual)
            values[star["id"]] = residual
    return values, {"insideWcs": within, "aperturesPassed": len(values), "headers": meta}


def run(mode, destination):
    assert mode in ("capture", "replay")
    plan = parsed(HERE / "protocollo.json", PLAN)
    base = HERE.parent
    source = base / "BKL046-DECam-nuovi-campi-v437"
    pair, = parsed(source / "riscontro.json", plan["priorSelection"])["selected"]
    assert (pair["field"], pair["programme"]) == (plan["field"], plan["programme"])
    acquisition = parsed(source / "acquisizione.json", plan["acquisition"])
    footprints = parsed(source / "riscontro-geometria.json", plan["geometry"])
    assert footprints["allQualified"] is True and footprints["acquisitionSha256"] == plan["acquisition"]
    prior = set().union(*(parsed(base / row["folder"] / "riscontro.json", row["resultSha256"])["stars"]
                         for row in plan["priorCohorts"].values()))
    donors = parsed(base / "BKL046-DECam-SkyMapper-coorte-estesa-v400/riscontro.json",
                    plan["earlierDonorCohorts"])
    prior.update(sid for field in donors["fields"] for sid in field["qualified"])
    assert prior
    helper = base / "BKL046-DECam-NGC1365-SkyMapper-v405/verifica.py"
    photo = library(helper, plan["catalogueAndWcs"], HERE / helper.name)
    np, fits, geom = (photo[name] for name in ("np", "fits", "geometry"))
    aperture = base / "BKL046-DECam-cromatico-g-r-v325"
    settings = parsed(aperture / "protocollo.json", plan["aperturePlan"])
    evaluate = library(aperture / "misura.py", plan["aperture"])["evaluate"]
    fitter = library(base / "BKL046-DECam-SkyMapper-CCD-escluso-v410/verifica.py", plan["heldCcd"])
    ccds = plan["ccds"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        catalogues = dict(zip(ccds, pool.map(
            lambda ccd: photo["catalogue"](ccd, *footprints["detectors"][ccd]["intersection"], mode == "capture"),
            ccds), strict=True))
    all_candidates = [star for _, candidates in catalogues.values() for star in candidates]
    sid_count = Counter(star["id"] for star in all_candidates)
    oid_count = Counter(star["objectId"] for star in all_candidates)
    overlap_before = set(sid_count) & prior
    measurements, counts = {}, {}
    with ExitStack() as stack:
        frames = {}
        for role, item in acquisition["files"].items():
            file = FITS / item["file"]
            with file.open("rb") as stream:
                assert file_digest(stream, "sha256").hexdigest() == item["sha256"]
            frames[role] = stack.enter_context(fits.open(file, lazy_load_hdus=False, memmap=False))
        for ccd, (reply, candidates) in catalogues.items():
            stars = [s for s in candidates if sid_count[s["id"]] == oid_count[s["objectId"]] == 1
                     and s["id"] not in prior]
            result, stages = {}, {}
            for band in BANDS:
                result[band], stages[band] = evaluate_band(frames, band, ccd, stars, geom, evaluate, settings, np)
            held = result["g"].keys() & result["r"].keys()
            counts[ccd] = {**reply, "catalogueQualified": len(stars), "paired": len(held), "perBand": stages}
            for star in stars:
                sid = star["id"]
                if sid in held:
                    assert sid not in measurements
                    measurements[sid] = {"ccd": ccd, "objectId": star["objectId"],
                                         "raw": {b: result[b][sid] for b in BANDS}}
    assert not (measurements.keys() & prior)
    groups = {ccd: {sid: {**v["raw"], "pairedColor": v["raw"]["g"]-v["raw"]["r"]}
                    for sid, v in measurements.items() if v["ccd"] == ccd} for ccd in ccds}
    folds = [fitter["evaluate_fold"](groups, ccd) for ccd in ccds]
    result = {"schema": "BKL046_DECAM_NGC7793_HELD_CCD_RESULT_V1", "protocolSha256": PLAN,
              "field": plan["field"], "programme": plan["programme"],
              "exposures": {b: acquisition["files"][b+"-sci"]["identity"]["EXPNUM"] for b in BANDS},
              "priorIdsCompared": len(prior), "catalogueOverlapExcluded": len(overlap_before),
              "acceptedIdOverlap": 0, "accepted": len(measurements), "catalogues": counts, "folds": folds,
              "passedGOnly": sum(row.get("models", {}).get("gOnly", {}).get("passes", False) for row in folds),
              "passedBothBands": sum(row.get("models", {}).get("bothBands", {}).get("passes", False) for row in folds),
              "nativeStarted": False, "scientificClosures": 0, "stars": measurements}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    run(*sys.argv[1:])

