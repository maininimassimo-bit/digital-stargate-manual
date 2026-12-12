import hashlib
import itertools
import json
from pathlib import Path

here = Path(__file__).parent
root = here.parent
plan = (here / "protocollo.json").read_bytes()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, pin):
    content = path.read_bytes()
    if sha(content) != pin:
        raise ValueError(f"Pin difforme: {path.name}")
    return content


raw_source = root / "BKL046-DECam-S12-raw-instcal-v523" / "verifica.py"
raw_code = read(raw_source, "f54563ccf731e16d0279ef46b1df2c4a88c46b21a3fb32078e2f53b4e41c19e2")
scope = {"__file__": str(raw_source)}
exec(compile(raw_code.decode().split("plan_bytes = ", 1)[0], "pinned-raw-loader", "exec"), scope)
np, fits, lap = (scope[k] for k in ("np", "fits", "lap"))

masters = root / "BKL046-DECam-S12-provenienza-InstCal-v527"
master_receipt = read(masters / "acquisizione-master.json", "b3f7dcbc0264f4fa2799399519c68e79fc6cbd1a6b4ecaa0fd049f77c61af795")
dome = root / "BKL046-DECam-dome-flat-holdout-catalogo-v521"
dome_receipt = read(dome / "acquisizione.json", "1ed1285dbbfcafbc495a4b07b9f4da08ebf233e56f9c96f7e1c5b2b9a4d12b37")
assigned = {"CAL21B_20210905": "2020B-0253", "DEC21A_20210305": "2021A-0244",
            "DEC21A_DB20210415": "2021A-0923"}


def regions(h, w):
    def region(y0, y1, x0, x1):
        a, b = np.meshgrid(np.arange(y0, y1, 4), np.arange(x0, x1, 4), indexing="ij")
        return a.ravel(), b.ravel()
    return {
        "center-00": region(512, 640, 256, 384),
        "center-01": region(512, 640, w-384, w-256),
        "center-10": region(h-640, h-512, 256, 384),
        "center-11": region(h-640, h-512, w-384, w-256),
        "edge-x-low": region(256, h-256, 20, 60),
        "edge-x-high": region(256, h-256, w-60, w-20),
        "edge-y-low": region(20, 60, 256, w-256),
        "edge-y-high": region(h-60, h-20, 256, w-256),
    }


def unit(values):
    lo, hi = np.quantile(values, [.01, .99])
    v = np.clip(values.astype(np.float64), lo, hi)
    v -= v.mean()
    magnitude = np.linalg.norm(v)
    if not magnitude:
        raise ValueError("Contrasto nullo")
    return v / magnitude


def correlate(master, active):
    h, w = master.shape
    calibrated = lap(master)
    current = lap(active)
    candidates = [(fy, fx, dy, dx) for fy, fx in itertools.product((False, True), repeat=2)
                  for dy, dx in itertools.product(range(9), repeat=2)]
    result = {}
    for location, (y, x) in regions(h, w).items():
        keep = np.isfinite(calibrated[y, x]) & (master[y, x] > 0)
        if int(keep.sum()) < 512:
            raise ValueError("Supporto insufficiente")
        y, x = y[keep], x[keep]
        shape = unit(calibrated[y, x])
        measured = []
        for fy, fx, dy, dx in candidates:
            oriented = current[::-1 if fy else 1, ::-1 if fx else 1]
            score = float(shape @ unit(oriented[y + dy, x + dx]))
            measured.append({"dy":dy,"dx":dx,"flipY":fy,"flipX":fx,"score":score})
        measured.sort(key=lambda c:-c["score"])
        winner, second = measured[:2]
        margin = winner["score"] - second["score"]
        passed = (winner["dx"], winner["dy"], winner["flipX"], winner["flipY"]) == (4,4,False,False)
        result[location] = {"winner":winner,"runnerUp":second,"margin":margin,"samples":len(y),
                            "passes":passed and winner["score"]>=.30 and margin>=.10}
    return result


results = []
for m in json.loads(master_receipt)["records"]:
    pair, = (value for prefix,value in assigned.items() if m["flatfil"].startswith(prefix+"_"))
    selected = [r for r in json.loads(dome_receipt)["records"] if r["window"] == pair]
    if len(selected)!=2 or not m["allChecksumsValid"]:
        raise ValueError("Copertura o checksum difformi")
    path = masters / m["file"]
    scope["verify"](path,m["sha256"])
    with fits.open(path,memmap=False) as image:
        ext = image["S12"]
        if ext.header["CCDNUM"]!=23 or ext.header["DETSEC"]!="[10241:12288,18433:22528]":
            raise ValueError("Identita S12 difforme")
        pixels = ext.data.astype(np.float32)
    if pixels.shape!=(4088,2040):
        raise ValueError("Geometria master difforme")
    for record in selected:
        path = dome / record["file"]
        scope["verify"](path,record["sha256"])
        head,h,active = scope["raw_active"](path)
        if h["DETSEC"] != "[10241:12288,18433:22528]" or head["OBSTYPE"]!="dome flat":
            raise ValueError("Identita dome difforme")
        results.append({"flatfil":m["flatfil"],"domeMd5":record["archiveMd5"],
                        "sciencePair":pair,"regions":correlate(pixels,active)})
print(json.dumps({"schema":json.loads(plan)["schema"],"protocolSha256":sha(plan),
                  "results":results,"nativeStarted":False,"scientificClosure":False},
                 indent=2,sort_keys=True))
