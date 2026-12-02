from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

HERE = Path(__file__).parent
PLAN = "dec515c61b4bcd81d53748890b58078d740f874126fb833d3459dc7c3a8b7c74"
ARCHIVE = Path("U:/coordinatore-r4-bkl046")
OUTPUT = ARCHIVE / "BKL046-DECam-NGC1365-FITS-v404"
R = ARCHIVE / "BKL046-DECam-controlli-indipendenti-FITS-v1"
CAP = 180 * 1024**2
IDENTITY = ("EXPNUM", "DATE-OBS", "OBSID", "FILTER", "EXPTIME", "PROCTYPE", "PLVER")
sys.path.insert(0, str(HERE.parent / "BKL046-ACS-WFC-runtime-7.2.0"))
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS


def checked_json(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return json.loads(data)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def acquire(path, url):
    part = path.with_suffix(".partial")
    with part.open("xb") as file:
        try:
            request = Request(url, headers={"User-Agent": "DigitalStarGate/BKL046"})
            with urlopen(request, timeout=50) as reply:
                count = 0
                while block := reply.read(1024**2):
                    if count == 0 and not block.startswith(b"SIMPLE  ="):
                        raise ValueError(f"Not FITS: {path.name}")
                    count += len(block)
                    if count > CAP:
                        raise ValueError(f"Limit exceeded: {path.name}")
                    file.write(block)
            if not count or count % 2880:
                raise ValueError(f"Incomplete FITS: {path.name}")
        except BaseException:
            file.close()
            part.unlink()
            raise
    part.rename(path)


def inspect(path, ccds, band, kind):
    size = path.stat().st_size
    assert 0 < size <= CAP and size % 2880 == 0
    with fits.open(path, lazy_load_hdus=False, memmap=True) as hdus:
        assert len(hdus) == 1 + len(ccds) and {h.name for h in hdus[1:]} == ccds.keys()
        main = hdus[0].header
        identity = {key: main[key] for key in IDENTITY}
        assert identity["EXPTIME"] == 55 and identity["PROCTYPE"].lower() == "instcal"
        assert identity["FILTER"].split()[0] == band
        headers = {}
        for ccd, expected in ccds.items():
            h = hdus[ccd].header
            assert all(h[key] == expected[kind][key] for key in ("CCDNUM", "NAXIS1", "NAXIS2"))
            checks = {key: key in h for key in ("CHECKSUM", "DATASUM")}
            if checks["CHECKSUM"]:
                assert hdus[ccd].verify_checksum() == 1
            if checks["DATASUM"]:
                assert hdus[ccd].verify_datasum() == 1
            calibration = {key: h.get(key, main.get(key)) for key in ("MAGZERO", "MAGZPT", "PHOTREF", "BUNIT")}
            headers[ccd] = {"checksAvailableVerified": checks, "calibration": calibration}
    return {"file": path.name, "bytes": size, "sha256": digest(path), "identity": identity, "ccd": headers}


def grid_support(rows, ccd, fractions, margin, radius):
    image_keys = [(i, band) for i in range(len(rows)) for band in ("g", "r")]
    with ExitStack() as stack:
        frames = {}
        for i, band in image_keys:
            pair = rows[i][band]
            parent = OUTPUT if band == "g" else R
            sci, dq = (stack.enter_context(fits.open(parent / pair[k]["file"], memmap=False))[ccd]
                       for k in ("sci", "dq"))
            shape = (sci.header["NAXIS2"], sci.header["NAXIS1"])
            assert (dq.header["NAXIS2"], dq.header["NAXIS1"]) == shape
            wcs = WCS(sci.header, relax=True)
            assert wcs.has_celestial
            frames[i, band] = (wcs, shape, sci.data, dq.data)
        results = []
        for i in range(len(rows)):
            wcs, (height, width), _, _ = frames[i, "r"]
            grid = np.array([[x * (width - 1), y * (height - 1)] for x in fractions for y in fractions])
            sky = wcs.all_pix2world(grid, 0)
            assert np.isfinite(sky).all() and np.max(np.abs(wcs.all_world2pix(sky, 0) - grid)) < .01
            geometry = np.ones(len(grid), dtype=bool)
            usable = np.ones(len(grid), dtype=bool)
            for transform, (ny, nx), sci, dq in frames.values():
                projected = transform.all_world2pix(sky, 0)
                for k, (x, y) in enumerate(projected):
                    if not (np.isfinite((x, y)).all() and margin <= x < nx - margin and margin <= y < ny - margin):
                        geometry[k] = usable[k] = False
                        continue
                    ix, iy = round(x), round(y)
                    sl = np.s_[iy-radius:iy+radius+1, ix-radius:ix+radius+1]
                    usable[k] &= bool(np.isfinite(sci[sl]).all() and np.all(dq[sl] == 0))
            results.append({"anchorRExposure": rows[i]["r"]["sci"]["identity"]["EXPNUM"],
                            "positions": len(grid), "commonInterior": int(geometry.sum()),
                            "commonFiniteUnmasked": int(usable.sum())})
    return {"ccd": ccd, "diagnosticGrid": results}


def main(mode, destination):
    assert mode in ("capture", "replay")
    plan = checked_json(HERE / "protocollo.json", PLAN)
    selected = checked_json(HERE.parent / "BKL046-DECam-coppie-campi-esterni-v403/riscontro-hdu.json",
                            plan["selectedHduSha256"])
    r_manifest = checked_json(R / "acquisizione.json", plan["rReceiptSha256"])["visits"]
    ccds = set(selected["requestedDetectors"])
    assert len(selected["rows"]) == 3 and ccds == {"N4", "N12", "S4", "S12"}
    OUTPUT.mkdir(exist_ok=True)
    jobs = [(i, band, kind) for i in range(3) for band in ("g", "r") for kind in ("sci", "dq")]

    def product(job):
        i, band, kind = job
        entry = selected["rows"][i]
        metadata = {ccd: row[band] for ccd, row in entry["qualifiedDetectorMetadata"].items()}
        assert metadata.keys() == ccds
        visit = entry[band + "Visit"]
        if band == "g":
            md5 = entry["gProducts"][kind]["md5sum"]
            indices = [0] + sorted(1 + int(c[kind]["hdu_idx"]) for c in metadata.values())
            url = f"https://astroarchive.noirlab.edu/api/retrieve/{md5}/?hdus=" + ",".join(map(str, indices))
            path = OUTPUT / f"{visit}-{kind}.fits"
            if mode == "capture" and not path.exists():
                acquire(path, url)
            info = inspect(path, metadata, band, kind)
            info.update({"archiveMd5": md5, "requestedHdus": indices})
        else:
            pinned = r_manifest[visit][kind]
            info = inspect(R / pinned["file"], metadata, band, kind)
            assert all(info[key] == pinned[key] for key in ("bytes", "sha256", "identity"))
            info.update({"archiveMd5": pinned["archiveMd5"], "requestedHdus": pinned["requestedHdus"]})
        print(band, visit, kind, info["bytes"], flush=True)
        return i, band, kind, info

    rows = [{"g": {}, "r": {}} for _ in selected["rows"]]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for i, band, kind, info in pool.map(product, jobs):
            rows[i][band][kind] = info
    for row in rows:
        for band in ("g", "r"):
            assert row[band]["sci"]["identity"] == row[band]["dq"]["identity"]
    assert len({row[band]["sci"]["identity"]["EXPNUM"] for row in rows for band in ("g", "r")}) == 6
    support = [grid_support(rows, ccd, plan["gridFractions"], plan["fitsMinimumInteriorMargin"],
                            plan["testSupportRadius"]) for ccd in sorted(ccds)]
    result = {"schema": "BKL046_NGC1365_FITS_APERTURE_SUPPORT_RESULT_V1", "planSha256": PLAN,
              "nativeStarted": False, "scientificClosures": 0, "rows": rows, "support": support}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
