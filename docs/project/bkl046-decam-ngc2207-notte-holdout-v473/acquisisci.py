from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).parent
BASE = Path("O:/")
PROTOCOL = "7561eb1db64dae2ef6b7c8f6b5f05c103095fe9fd97040d779687d1c36ea7ec1"
V457_CODE = "688a00e3cb92ef3e3168e035d31ec66cc9a8b0e51d0ac477f82411d558489953"
V457_PLAN = "bb5dfd157d6d3622e2475d66d358da9e04bcd735a65f953f68995bf7e0a0f3fe"


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def main(mode, output):
    if mode not in ("capture", "replay"):
        raise ValueError("Invalid mode")
    raw = checked(HERE / "protocollo.json", PROTOCOL)
    plan = json.loads(raw)
    root457 = BASE / "BKL046-DECam-NGC2207-prospettica-v457"
    v457code = root457 / "verifica.py"
    ns = {"__file__": str(v457code), "__name__": "pinned_fits_helpers"}
    exec(compile(checked(v457code, V457_CODE), str(v457code), "exec"), ns)
    earlier = json.loads(checked(root457 / "protocollo.json", V457_PLAN))
    f442 = BASE / "BKL046-DECam-NGC2207-FITS-v442"
    past_plan = json.loads(checked(f442 / "protocollo.json", earlier["fitsPlan"]))
    catalogue = json.loads(checked(BASE / "BKL046-DECam-notti-v441/riscontro.json", plan["sourcePins"]["v441"]))
    before = [json.loads(checked(path / "riscontro.json", plan["sourcePins"][key]))
              for path, key in ((f442, "v442"), (root457, "v457"))]
    previous_days = {night for entry in before for night in entry["filesByNight"]}
    previous_exps = {row["identity"]["EXPNUM"] for entry in before
                     for products in entry["filesByNight"].values() for row in products.values()}
    ranked = [row for row in catalogue["rankedNightPairs"]
              if row["field"] == "NGC2207" and row["night"] not in previous_days]
    chosen = []
    for expected in plan["datesAndProducts"]:
        pair, = (row for row in ranked if (row["programme"], row["night"]) ==
                 (expected["programme"], expected["night"]))
        actual = [{"band": b, "role": k, "visit": pair[b]["visit"],
                   "archiveFilename": pair[b][k]["archive_filename"], "md5": pair[b][k]["md5sum"]}
                  for b, k in ns["ROLES"]]
        if actual != expected["products"]:
            raise ValueError("Frozen products differ")
        chosen.append(pair)
    parser_path = BASE / "BKL046-DECam-controlli-indipendenti-v1/scegli-hdu.py"
    prefix, cut, _ = checked(parser_path, earlier["hduCode"]).decode().partition(
        "raw=(OUT/'riscontro.json').read_bytes()")
    if not cut:
        raise ValueError("HDU helper boundary differs")
    original = sys.argv
    try:
        sys.argv = [str(parser_path), str(HERE), mode]
        parser = ns["library"](parser_path, prefix)
    finally:
        sys.argv = original
    archive = Path(plan["archive"])
    if mode == "capture":
        archive.mkdir(exist_ok=True)
    old = {} if mode == "capture" else json.loads((HERE / "acquisizione.json").read_bytes())["filesByNight"]
    ccds = plan["detectors"]
    packets = ns["records"](chosen, ccds, parser)
    fits_code = f442 / "verifica.py"
    verify = ns["library"](fits_code, checked(fits_code, earlier["fitsCode"]))
    verify["TARGET"] = archive
    downloader = verify["library"](BASE / "BKL046-DECam-NGC1365-FITS-v404/acquisisci.py",
                                  past_plan["downloadCode"])
    geometry = verify["library"](BASE / "BKL046-DECam-NGC1365-SkyMapper-v405/verifica.py",
                                past_plan["geometryCode"])
    jobs = [(packet, b, k) for packet in packets for b, k in ns["ROLES"]]
    result = {row["night"]: {} for row in chosen}
    with ThreadPoolExecutor(max_workers=2) as pool:
        complete = pool.map(lambda job: verify["inspect"](job, downloader, mode, old), jobs)
        for (packet, band, role), row in zip(jobs, complete, strict=True):
            result[packet["pair"]["night"]][band+"-"+role] = row
    if sum(map(len, result.values())) != 16:
        raise ValueError("Missing selected products")
    exposure_ids = set()
    for products in result.values():
        for band in ("g", "r"):
            science, dq = (products[band+"-"+k]["identity"] for k in ("sci", "dq"))
            if science != dq or science["EXPNUM"] in previous_exps | exposure_ids:
                raise ValueError("Exposure mismatch or overlap")
            exposure_ids.add(science["EXPNUM"])
    body = {"schema": "BKL046_NGC2207_PHOTOMETRIC_SELECTOR_PROSPECTIVE_INPUT_V1",
            "protocolSha256": sha256(raw).hexdigest(), "filesByNight": result,
            "archive": plan["archive"], "sourceReceipts": {r["pair"]["night"]: r["sources"] for r in packets},
            "geometry": verify["geometry"](result, past_plan, geometry),
            "zeroPoints": ns["zero_points"](result, archive, downloader["fits"], ccds),
            "photometryEvaluated": False, "nativeStarted": False, "scientificClosures": 0}
    parser["save"](output, parser["jsonbytes"](body))


if __name__ == "__main__":
    main(*sys.argv[1:])
