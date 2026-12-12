from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import isfinite, log10
from pathlib import Path
import sys


HERE = Path(__file__).parent
ROLES = [(b, k) for b in ("g", "r") for k in ("sci", "dq")]


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def library(path, source):
    context = {"__file__": str(path), "__name__": "pinned_dependency"}
    exec(compile(source, str(path), "exec"), context)
    return context


def records(picks, ccds, parser):
    def fetch(job):
        pair, (band, kind) = job
        entry = pair[band]
        columns = parser["FIELDS"] + (parser["WCS"] if kind == "sci" else [])
        return parser["hdu"](entry["visit"], entry[kind], columns)

    jobs = [(pair, role) for pair in picks for role in ROLES]
    with ThreadPoolExecutor(max_workers=2) as pool:
        by_pair = dict(zip(((pair["night"], *role) for pair, role in jobs), pool.map(fetch, jobs), strict=True))
    output = []
    for pair in picks:
        night = pair["night"]
        replies = {(band, kind): by_pair[night, band, kind] for band, kind in ROLES}
        assert all(set(ccds) <= indexed.keys() for indexed, _ in replies.values())
        indexed = {ccd: {band: {kind: replies[band, kind][0][ccd] for kind in ("sci", "dq")}
                         for band in ("g", "r")} for ccd in ccds}
        for ccd, bands in indexed.items():
            shape = {(row["CCDNUM"], row["NAXIS1"], row["NAXIS2"]) for group in bands.values() for row in group.values()}
            assert len(shape) == 1
            assert all(isinstance(row["sci"][name[4:]], (int, float)) and isfinite(row["sci"][name[4:]])
                       for row in bands.values() for name in parser["WCS"])
        output.append({"pair": pair, "indexed": indexed, "sources": {f"{b}-{k}": row[1] for (b, k), row in replies.items()}})
    return output


def zero_points(rows, folder, fits, ccds):
    observed = {}
    for night, products in rows.items():
        observed[night] = {}
        for band in ("g", "r"):
            with fits.open(folder / products[f"{band}-sci"]["file"], memmap=True) as image:
                exposure = image[0].header["EXPTIME"]
                cells = {}
                for ccd in ccds:
                    z, zpt, ref = [image[ccd].header.get(key, image[0].header.get(key))
                                   for key in ("MAGZERO", "MAGZPT", "PHOTREF")]
                    present = isinstance(z, (int, float)) and isfinite(z) and 0 < z < 40
                    consistent = zpt is None or (present and isinstance(zpt, (int, float)) and
                                                  abs(z-zpt-2.5*log10(exposure)) < .002)
                    cells[ccd] = {"magzero": z, "magzpt": zpt, "reference": ref,
                                   "usable": bool(present and consistent)}
                observed[night][band] = cells
    return observed


def main(mode, output):
    raw = (HERE / "protocollo.json").read_bytes()
    plan = json.loads(raw)
    base = HERE.parent
    json_file = base / "BKL046-DECam-notti-v441/riscontro.json"
    archived = json.loads(checked(json_file, plan["discovery"]))
    f442 = base / "BKL046-DECam-NGC2207-FITS-v442"
    prior = json.loads(checked(f442 / "riscontro.json", plan["priorFits"]))
    prior_protocol = json.loads(checked(f442 / "protocollo.json", plan["fitsPlan"]))
    p456 = base / "BKL046-DECam-sola-r-v456/riscontro.json"
    checked(p456, plan["v456Result"])
    assert archived["pixelsRead"] is False
    picks = [row for row in archived["rankedNightPairs"] if row["field"] == "NGC2207"
             and row["programme"] == "2023A-237157" and row["night"] not in prior["nights"]][:2]
    assert [row["night"] for row in picks] == plan["chosenOrder"]
    parser_path = base / "BKL046-DECam-controlli-indipendenti-v1/scegli-hdu.py"
    source, _, _ = checked(parser_path, plan["hduCode"]).decode().partition("raw=(OUT/'riscontro.json').read_bytes()")
    assert mode in ("capture", "replay")
    original_argv = sys.argv
    try:
        sys.argv = [str(parser_path), str(HERE), mode]
        parser = library(parser_path, source)
    finally:
        sys.argv = original_argv
    ccds = plan["detectors"]
    packets = records(picks, ccds, parser)
    image_path = f442 / "verifica.py"
    verify = library(image_path, checked(image_path, plan["fitsCode"]))
    root = Path(plan["archive"])
    verify["TARGET"] = root
    if mode == "capture":
        root.mkdir(exist_ok=True)
    prior_ids = {row["identity"]["EXPNUM"] for products in prior["filesByNight"].values() for row in products.values()}
    old = ({} if mode == "capture" else json.loads((HERE / "riscontro.json").read_bytes())["filesByNight"])
    tool = verify["library"](base / "BKL046-DECam-NGC1365-FITS-v404/acquisisci.py", prior_protocol["downloadCode"])
    helper = verify["library"](base / "BKL046-DECam-NGC1365-SkyMapper-v405/verifica.py", prior_protocol["geometryCode"])
    jobs = [(row, band, kind) for row in packets for band, kind in ROLES]
    downloaded = {row["pair"]["night"]: {} for row in packets}
    with ThreadPoolExecutor(max_workers=3) as pool:
        completed = pool.map(lambda job: verify["inspect"](job, tool, mode, old), jobs)
        for (row, band, kind), record in zip(jobs, completed, strict=True):
            assert record["identity"]["EXPNUM"] not in prior_ids
            downloaded[row["pair"]["night"]][f"{band}-{kind}"] = record
    for night, row in downloaded.items():
        assert all(row[f"{band}-sci"]["identity"] == row[f"{band}-dq"]["identity"] for band in ("g", "r"))
        assert row["g-sci"]["identity"]["EXPNUM"] != row["r-sci"]["identity"]["EXPNUM"]
    geometry = verify["geometry"](downloaded, prior_protocol, helper)
    zeros = zero_points(downloaded, root, tool["fits"], ccds)
    result = {"schema": "BKL046_DECAM_NGC2207_PROSPECTIVE_FITS_RESULT_V1", "protocolSha256": sha256(raw).hexdigest(),
              "filesByNight": downloaded, "sourceReceipts": {r["pair"]["night"]: r["sources"] for r in packets},
              "geometry": geometry, "zeroPoints": zeros, "archive": plan["archive"],
              "pixelsMeasured": False, "nativeStarted": False, "scientificClosures": 0}
    assert Path(output).parent.resolve() == HERE
    parser["save"](Path(output).name, parser["jsonbytes"](result))


if __name__ == "__main__":
    main(*sys.argv[1:])

