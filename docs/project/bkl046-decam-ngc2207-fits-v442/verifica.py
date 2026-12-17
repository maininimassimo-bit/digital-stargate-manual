from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError


HERE = Path(__file__).parent
PLAN = "0fd4c8a1acf97b0027b47ce09b7a1e115e65f2f7641de1ead9c985198d5b00aa"
TARGET = Path(r"U:\coordinatore-r4-bkl046\BKL046-DECam-NGC2207-FITS-v442")
ROLES = [(b, k) for b in ("g", "r") for k in ("sci", "dq")]


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def library(path, pin):
    result = {"__file__": str(path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), result)
    return result


def inspect(job, tool, mode, old):
    record, band, kind = job
    exposure = record["pair"][band]
    archived = exposure[kind]
    assert re.fullmatch(r"[a-f0-9]{32}", archived["md5sum"])
    ccds = {ccd: row[band][kind] for ccd, row in record["indexed"].items()}
    hdus = [0]+sorted(1+int(cell["hdu_idx"]) for cell in ccds.values())
    uri = f"https://astroarchive.noirlab.edu/api/retrieve/{archived['md5sum']}/?hdus=" + ",".join(map(str, hdus))
    path = TARGET / f"{exposure['visit']}-{kind}.fits"
    if mode == "capture" and not path.exists():
        tool["acquire"](path, uri)
    size = path.stat().st_size
    assert 0 < size <= tool["CAP"] and size % 2880 == 0
    pin = tool["digest"](path)
    if mode == "replay":
        previous = old[record["pair"]["night"]][band+"-"+kind]
        assert pin == previous["sha256"] and size == previous["bytes"]
    with tool["fits"].open(path, lazy_load_hdus=False, memmap=True) as image:
        assert len(image) == 1+len(ccds) and {ext.name for ext in image[1:]} == ccds.keys()
        identity = {key: image[0].header[key] for key in tool["IDENTITY"]}
        assert identity["FILTER"] == archived["ifilter"] and identity["EXPTIME"] == archived["exposure"]
        assert identity["PROCTYPE"].lower() == "instcal"
        assert identity["DATE-OBS"][:10] == record["pair"]["night"]
        checks_verified = {}
        for ccd, expected in ccds.items():
            ext = image[ccd]
            assert all(ext.header[key] == expected[key] for key in ("CCDNUM", "NAXIS1", "NAXIS2"))
            present = []
            for key, check in (("CHECKSUM", ext.verify_checksum), ("DATASUM", ext.verify_datasum)):
                if key in ext.header:
                    assert check() == 1, (path.name, ccd, key)
                    present.append(key)
            checks_verified[ccd] = present
    return {"file": path.name, "archiveProductMd5": archived["md5sum"], "requestedHdus": hdus,
            "bytes": size, "sha256": pin, "identity": identity, "checksVerified": checks_verified}


def geometry(rows, plan, helper):
    np, fits, geom = (helper[name] for name in ("np", "fits", "geometry"))
    with ExitStack() as stack:
        frames = {(night, band): stack.enter_context(fits.open(TARGET / products[band+"-sci"]["file"],
                                                              memmap=True))
                  for night, products in rows.items() for band in ("g", "r")}
        compiled = {ccd: {key: geom(image[ccd].header) for key, image in frames.items()}
                    for ccd in plan["ccds"]}
        margins = plan["pixelMargin"]
        fractions = plan["gridFractions"]
        output = {}
        for ccd, footprints in compiled.items():
            visits = {}
            for night in rows:
                a, b = [footprints[night, band] for band in ("g", "r")]
                lo, hi = np.maximum(a[2], b[2]), np.minimum(a[3], b[3])
                smaller = min(float(np.prod(item[3]-item[2])) for item in (a, b))
                overlap = float(np.prod(np.maximum(hi-lo, 0))) / smaller
                wcs, (height, width), *bounds = b
                grid = np.array([[x*(width-1), y*(height-1)] for x in fractions for y in fractions])
                sky = wcs.all_pix2world(grid, 0)
                assert np.isfinite(sky).all() and np.max(np.abs(wcs.all_world2pix(sky, 0)-grid)) < .01
                supported = {}
                for key, (transform, (ny, nx), *_bounds) in footprints.items():
                    points = transform.all_world2pix(sky, 0)
                    x, y = points.T
                    supported[key] = (np.isfinite(points).all(axis=1) & (x >= margins) & (x < nx-margins)
                                      & (y >= margins) & (y < ny-margins))
                all_frames = np.logical_and.reduce(list(supported.values()))
                own = supported[night, "g"] & supported[night, "r"]
                visits[night] = {"fraction": overlap, "meetsIntraNightGate": overlap >= plan["minIntraNightOverlap"],
                                 "box": [lo.tolist(), hi.tolist()], "gridSize": len(grid),
                                 "inBothBands": int(own.sum()), "inAllFrames": int(all_frames.sum()),
                                 "inFrame": {f"{day}-{band}": int(value.sum())
                                             for (day, band), value in supported.items()}}
            output[ccd] = visits
    return output


def main(mode, destination):
    assert mode in ("capture", "replay")
    plan = json.loads(checked(HERE / "protocollo.json", PLAN))
    base = HERE.parent
    hdu = base / "BKL046-DECam-notti-v441/riscontro-hdu.json"
    records = json.loads(checked(hdu, plan["hduResult"]))["metadata"]
    assert len(records) == plan["expectedPairs"] and all(row["criterionMet"] and
                row["pair"]["field"] == plan["field"] and set(row["indexed"]) == set(plan["ccds"])
                for row in records)
    jobs = [(record, band, kind) for record in records for band, kind in ROLES]
    tool = library(base / "BKL046-DECam-NGC1365-FITS-v404/acquisisci.py", plan["downloadCode"])
    helper = library(base / "BKL046-DECam-NGC1365-SkyMapper-v405/verifica.py", plan["geometryCode"])
    old = {}
    if mode == "replay":
        old = json.loads((HERE / "riscontro.json").read_bytes())["filesByNight"]
    else:
        TARGET.mkdir(exist_ok=True)

    def verify(job):
        try:
            return inspect(job, tool, mode, old)
        except (HTTPError, URLError, TimeoutError) as error:
            record, band, kind = job
            print(record["pair"]["night"], band, kind, type(error).__name__, getattr(error, "code", ""), flush=True)
            return None

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(verify, jobs))
    assert all(item is not None for item in results), "Missing downloads. Rerun capture to fetch only missing products."
    rows = {record["pair"]["night"]: {} for record in records}
    for (record, band, kind), item in zip(jobs, results, strict=True):
        rows[record["pair"]["night"]][band+"-"+kind] = item
    for night, products in rows.items():
        for band in ("g", "r"):
            assert products[band+"-sci"]["identity"] == products[band+"-dq"]["identity"], (night, band)
        assert products["g-sci"]["identity"]["EXPNUM"] != products["r-sci"]["identity"]["EXPNUM"]
    overlap = geometry(rows, plan, helper)
    passed = {night: all(ccd[night]["meetsIntraNightGate"] for ccd in overlap.values()) for night in rows}
    record = {"schema": "BKL046_DECAM_NGC2207_FITS_RESULT_V1", "protocolSha256": PLAN,
              "nights": {row["pair"]["night"]: row["pair"]["programme"] for row in records},
              "filesVerified": len(results), "filesByNight": rows, "geometry": overlap,
              "geometryPassedByNight": passed, "pixelValuesEvaluated": False,
              "nativeStarted": False, "scientificClosures": 0}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(record, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*sys.argv[1:])

