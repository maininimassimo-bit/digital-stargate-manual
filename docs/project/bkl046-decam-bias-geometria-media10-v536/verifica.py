import hashlib
import itertools
import json
import sys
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

masters = root / "BKL046-DECam-S12-provenienza-bias-v534"
master_receipt = read(masters / "acquisizione-bias.json", "7a8351c3b5f1488553d41bdfdf514988060b87b80bb4f2ae350460db013c7df0")
dome = here
dome_receipt = read(dome / "acquisizione.json", sys.argv[1])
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
        keep = np.isfinite(calibrated[y, x])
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
    pair = m["archiveMd5"]
    selected = [r for r in json.loads(dome_receipt)["records"] if r["window"] == pair]
    if len(selected)!=10 or not m["allChecksumsValid"]:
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
    raw_sum = np.zeros((4096,2048),dtype=np.float64)
    for record in selected:
        path = dome / record["file"]
        scope["verify"](path,record["sha256"])
        head,h,active = scope["raw_active"](path)
        if h["DETSEC"] != "[10241:12288,18433:22528]" or head["OBSTYPE"]!="zero":
            raise ValueError("Identita dome difforme")
        if any(c!={"checksum":1,"datasum":1} for c in record["checksums"]):
            raise ValueError("Integrita FITS insufficiente")
        raw_sum += active
    pooled = raw_sum / len(selected)
    results.append({"biasfil":m["biasfil"],"rawZeroMd5s":[r["archiveMd5"] for r in selected],
                    "masterMd5":pair,"regions":correlate(pixels,pooled)})
print(json.dumps({"schema":json.loads(plan)["schema"],"protocolSha256":sha(plan),
                  "results":results,"nativeStarted":False,"scientificClosure":False},
                 indent=2,sort_keys=True))
