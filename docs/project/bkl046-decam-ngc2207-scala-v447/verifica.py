from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).parent
PLAN = "079f4544aa401a6f9c0b23b3c68df05d30eebd085a5153b502572a8590b088f8"
RAW = Path(r"U:\coordinatore-r4-bkl046\BKL046-DECam-NGC2207-FITS-v442")
DERIVED = Path(r"U:\coordinatore-r4-bkl046\BKL046-DECam-NGC2207-scala-v447")
BANDS = ("g", "r")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def loaded(path, pin):
    return json.loads(checked(path, pin))


def library(path, pin, virtual=None):
    ns = {"__file__": str(virtual or path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), ns)
    return ns


def archive_inputs(row, reference, hdu, tools, mode, ccds, previous):
    derived, = [e for e in row["scienceReductions"] if e["processingStage"] == "skysub"]
    digest = derived["archiveMd5"]
    response = loaded(reference / f"{row['exposure']}.reply.json", row["replySha256"])
    product, = [item for item in response[1:] if item["md5sum"] == digest]
    assert product["proc_type"] == "skysub" and product["prod_type"] == "image"
    tag = derived["archiveProduct"].split("_oki_", 1)[0]
    index, receipt = hdu["hdu"](tag, product, hdu["FIELDS"]+hdu["WCS"])
    assert set(ccds).issubset(index)
    wanted = [0]+sorted(1+int(index[ccd]["hdu_idx"]) for ccd in ccds)
    path = DERIVED / (tag+"-skysub.fits")
    uri = f"https://astroarchive.noirlab.edu/api/retrieve/{digest}/?hdus=" + ",".join(map(str, wanted))
    if mode == "capture" and not path.exists():
        tools["acquire"](path, uri)
    pin = tools["digest"](path)
    size = path.stat().st_size
    assert 0 < size <= tools["CAP"] and size % 2880 == 0
    if mode == "replay":
        saved = previous[f"{row['night']}-{row['band']}"]["derived"]
        assert pin == saved["sha256"] and size == saved["bytes"]
    return path, {"archiveMd5": digest, "file": path.name, "sha256": pin, "bytes": size,
                  "requestedHdus": wanted, "hduReceipt": receipt}, derived, index


def compare(original, sky, dq, cohort, photo, evaluate, settings, plan):
    np = photo["np"]
    one, shape, *_ = photo["geometry"](original.header)
    two, other, *_ = photo["geometry"](sky.header)
    for key in ("CCDNUM", "NAXIS1", "NAXIS2"):
        assert original.header[key] == sky.header[key] == dq.header[key]
    assert shape == other
    height, width = shape
    grid = np.array([[x*(width-1), y*(height-1)] for x in (.1,.5,.9) for y in (.1,.5,.9)])
    recovered = two.all_world2pix(one.all_pix2world(grid, 0), 0)
    grid_delta = float(np.max(np.abs(recovered-grid)))
    coordinates = [[s["ra"], s["dec"]] for s in cohort.values()]
    positions = one.all_world2pix(coordinates, 0)
    sky_positions = two.all_world2pix(coordinates, 0)
    star_delta = float(np.max(np.abs(positions-sky_positions)))
    geometry = max(grid_delta, star_delta) <= plan["geometryTolerancePixels"]
    if not geometry:
        return {"expectedStars": len(cohort), "geometryMatched": False, "gridDelta": grid_delta,
                "starDelta": star_delta, "passes": False, "reason": "WCS_DIFFERS"}
    saturation = min(original.header[key] for key in ("SATURATA", "SATURATB"))
    for key in ("SATURATA", "SATURATB"):
        assert key not in sky.header or sky.header[key] == original.header[key]
    base = (original.data, dq.data, saturation, {})
    derived = (sky.data, dq.data, saturation, {})
    differences = []
    actual = 0
    for pos in positions:
        x, y = pos
        assert 24 <= x < width-24 and 24 <= y < height-24
        opt, _ = evaluate(base, pos, settings)
        candidate, _ = evaluate(derived, pos, settings)
        orig = opt.get("fixed-0", {})
        branch = candidate.get("fixed-0", {})
        if "instrumentalMag5" in orig:
            actual += 1
            if "instrumentalMag5" in branch:
                differences.append(branch["instrumentalMag5"]-orig["instrumentalMag5"])
    assert actual == len(cohort)
    paired = len(differences)
    median = float(np.median(differences)) if differences else None
    p90 = float(np.percentile(np.abs(differences), 90)) if differences else None
    qualified = (paired/actual >= plan["minimumPairedFraction"] and median is not None
                 and abs(median) <= plan["medianMagnitudeTolerance"]
                 and p90 <= plan["p90AbsoluteMagnitudeTolerance"])
    return {"expectedStars": actual, "geometryMatched": True, "gridDelta": grid_delta, "starDelta": star_delta,
            "paired": paired, "medianMagDifference": median, "p90AbsMagDifference": p90,
            "passes": qualified}


def run(mode, path):
    assert Path(sys.argv[1]).resolve() == HERE and mode in ("capture", "replay")
    plan = loaded(HERE / "protocollo.json", PLAN)
    base = HERE.parent
    reference = base / "BKL046-DECam-NGC2207-zeropoint-v446"
    exact = loaded(reference / "riscontro.json", plan["archiveZeroPoints"])
    original = loaded(base / "BKL046-DECam-NGC2207-FITS-v442/riscontro.json", plan["fitsResult"])
    previous = base / "BKL046-DECam-NGC2207-fotometria-v443"
    result = loaded(previous / "riscontro.json", plan["photometryResult"])
    old = loaded(previous / "protocollo.json", plan["photometryPlan"])
    old_photo = loaded(base / "BKL046-DECam-NGC7793-SkyMapper-v438/protocollo.json", old["v438Plan"])
    helper = base / "BKL046-DECam-NGC1365-SkyMapper-v405/verifica.py"
    photo = library(helper, old_photo["catalogueAndWcs"], previous / helper.name)
    aperture = base / "BKL046-DECam-cromatico-g-r-v325"
    evaluate = library(aperture / "misura.py", old_photo["aperture"])["evaluate"]
    settings = loaded(aperture / "protocollo.json", old_photo["aperturePlan"])
    tool = library(base / "BKL046-DECam-NGC1365-FITS-v404/acquisisci.py", plan["downloader"])
    parser = base / "BKL046-DECam-controlli-indipendenti-v1/scegli-hdu.py"
    directly, _ = checked(parser, plan["hduParser"]).decode().split("raw=(OUT/'riscontro.json').read_bytes()")
    before = "['proc_type','instcal']"
    assert directly.count(before) == 1
    hdu = {"__file__": str(parser), "__name__": "pinned_hdu_parser"}
    exec(compile(directly.replace(before, "['proc_type','skysub']"), str(parser), "exec"), hdu)
    ccds = old["ccds"]
    cohorts = {}
    for ccd in ccds:
        row = result["catalogue"][ccd]
        checked(previous / f"{ccd}.adql", row["querySha256"])
        checked(previous / f"{ccd}.vot", row["replySha256"])
        _, available = photo["catalogue"](ccd, *row["box"], False)
        ids = set(next(iter(result["commonStarMeasurements"].values()))[ccd])
        cohorts[ccd] = {star["id"]: star for star in available if star["id"] in ids}
        assert cohorts[ccd].keys() == ids and len(ids) == result["commonByDetector"][ccd]
    previous_capture = {}
    if mode == "capture":
        DERIVED.mkdir(exist_ok=True)
    else:
        previous_capture = json.loads((HERE / "riscontro.json").read_bytes())["exposures"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        fitted = list(pool.map(lambda row: archive_inputs(row, reference, hdu, tool, mode, ccds, previous_capture),
                               exact["exposures"]))
    rows = {}
    for row, (derived_file, derived, pinned_header, index) in zip(exact["exposures"], fitted, strict=True):
        day, band = row["night"], row["band"]
        original_tickets = original["filesByNight"][day]
        with ExitStack() as stack:
            sci, dq = (original_tickets[band+"-"+kind] for kind in ("sci", "dq"))
            inputs = []
            for item in (sci, dq):
                source = RAW / item["file"]
                assert tool["digest"](source) == item["sha256"]
                inputs.append(stack.enter_context(photo["fits"].open(source, memmap=False)))
            other = stack.enter_context(photo["fits"].open(derived_file, memmap=False))
            assert len(other) == 5 and {ext.name for ext in other[1:]} == set(ccds)
            assert all(other[0].header[key] == value for key, value in pinned_header["identity"].items())
            assert all(other[0].header.get(key) == value for key, value in pinned_header["header"].items())
            rows[f"{day}-{band}"] = {"derived": derived, "originalSha256": sci["sha256"], "dqSha256": dq["sha256"],
                                    "originalBunit": inputs[0][0].header.get("BUNIT"),
                                    "derivedBunit": other[0].header.get("BUNIT"),
                                    "perDetector": {ccd: compare(inputs[0][ccd], other[ccd], inputs[1][ccd],
                                                                 cohorts[ccd], photo, evaluate, settings, plan)
                                                    for ccd in ccds}}
    payload = {"schema": "BKL046_DECAM_NGC2207_SKYSUB_SCALE_RESULT_V1", "protocolSha256": PLAN,
               "exposures": rows, "allCellsPassed": all(item["passes"] for row in rows.values()
                                                     for item in row["perDetector"].values()),
               "zeroPointsApplied": False, "nativeStarted": False, "scientificClosures": 0}
    with Path(path).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(payload, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    run(*sys.argv[2:])

