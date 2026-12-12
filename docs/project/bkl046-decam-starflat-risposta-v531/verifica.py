import hashlib
import io
import json
from contextlib import redirect_stdout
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


dome = root / "BKL046-DECam-dome-flat-holdout-catalogo-v521"
flat_scope = {"__file__": str(dome / "verifica.py")}
flat_code = read(dome / "verifica.py", "412da1511e48bb6d86904318f466432c185f41c96984ecbe444fe1c1fd0de5dd")
read(dome / "protocollo-misura.json", "e865060b35fb3b760f7c1ae86308e9bd3498539f59ddade6e49fe6a88b826172")
with redirect_stdout(io.StringIO()) as replay:
    exec(compile(flat_code, "pinned-dome-analysis", "exec"), flat_scope)
baseline = read(dome / "riscontro.json", "20de9778ffdd57eb21e1fb70b1a9fb39d47f3c6dd4d648247dfb4961e98a9d5b")
if json.loads(replay.getvalue()) != json.loads(baseline):
    raise ValueError("Replica dome flat difforme")

reference = root / "BKL046-DECam-S12-raw-instcal-v523"
target = root / "BKL046-DECam-S12-bordo-bersagli-v525"
geometry = root / "BKL046-DECam-S12-bordo-geometria-v524"
sources = [
    (reference, "282fc5d677de9573f72e138ee031c707f6cc58cfa12e951213adfb9820238772",
     geometry / "riscontro-denso.json", "5638051802d333dba71792e574caf87567d28a145c8c9a09ba0e18a17c0a0af1"),
    (target, "0b6e458418324b60f82adde32ccd98b24cd9a6851b21321bd895718f0713524d",
     target / "riscontro.json", "361728d358d261c01336d8c95ad5a994b68f21f01b899e66507cd7c565db5b35"),
]
obs = root / "BKL046-DECam-bordi-holdout-FITS-v519"
visits = json.loads(read(obs / "acquisizione.json",
    "95be935b891b20aaa8f2c5ed5d400be6490ab5590ea91d4e60620ef389efeafe"))["visits"]
raw_code = read(reference / "verifica.py", "f54563ccf731e16d0279ef46b1df2c4a88c46b21a3fb32078e2f53b4e41c19e2")
raw_scope = {"__file__": str(reference / "verifica.py")}
prefix = raw_code.decode().split("plan_bytes = ", 1)[0]
exec(compile(prefix, "pinned-raw-loader", "exec"), raw_scope)
np = raw_scope["np"]
fits = raw_scope["fits"]
lap = raw_scope["lap"]
y, x = flat_scope["y"], flat_scope["x"]
distance = flat_scope["distance"]
is_corner = (np.minimum(x, 2048 - x) < 96) & (np.minimum(y, 4096 - y) < 96)
edge = (distance >= 16) & (distance < 64) & ~is_corner
center = flat_scope["center"]
tile = ((x // 256) + (y // 256)) % 2


def response_map(active, science, dq):
    raw = lap(active)
    raw = raw[1:-1, 1:-1]
    cal = lap(science)
    candidate = np.isfinite(raw) & np.isfinite(cal) & (np.abs(raw) >= 5)
    physical = (active > 0) & (active < 30000)
    candidate[1:-1, 1:-1] &= (
        physical[2:-2, 2:-2] & physical[1:-3, 2:-2] & physical[3:-1, 2:-2]
        & physical[2:-2, 1:-3] & physical[2:-2, 3:-1]
        & (dq[1:-1, 1:-1] == 0) & (dq[:-2, 1:-1] == 0) & (dq[2:, 1:-1] == 0)
        & (dq[1:-1, :-2] == 0) & (dq[1:-1, 2:] == 0))
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(candidate, cal / raw, np.nan)
    ratio = np.where(ratio > 0, ratio, np.nan)
    full = np.pad(ratio, 1, constant_values=np.nan)
    blocks = full.reshape(256, 16, 128, 16).transpose(0, 2, 1, 3)
    support = np.isfinite(blocks).sum(axis=(2, 3)) >= 32
    result = np.full(support.shape, np.nan)
    result[support] = np.nanmedian(blocks[support], axis=(1, 2))
    return result


def compare(response, pipeline_flat):
    base = 1 / pipeline_flat
    hypotheses = {"masterOnly": base}
    for key, star in star_designs.items():
        hypotheses[f"multiply/{key}"] = base * star
        hypotheses[f"divide/{key}"] = base / star
    available = np.isfinite(response)
    for design in hypotheses.values():
        available &= np.isfinite(design)
    rows = []
    for split in (0, 1):
        err = {}
        training = center & available & (tile == split)
        for key, design in hypotheses.items():
            predicted = np.zeros_like(response)
            for half in (x < 1024, x >= 1024):
                train = half & training
                if int(train.sum()) < 128:
                    raise ValueError("Supporto di fit insufficiente")
                scalar = float(np.median(response[train] / design[train]))
                predicted[half] = scalar * design[half]
            err[key] = response / predicted - 1
        scores = {key: float(np.quantile(np.abs(value[training]), .95)) for key,value in err.items()}
        selected = min((key for key in scores if key != "masterOnly"), key=lambda key:(scores[key],key))
        bands = {}
        for name, region in {"16-64": edge, "center": center & (tile != split)}.items():
            hold = region & available
            coverage = int(hold.sum()) / int(region.sum())
            values = {key: float(np.quantile(np.abs(err[key][hold]),.95))
                      for key in ("masterOnly",selected)} if coverage>=.8 else None
            bands[name] = {"coverage":coverage,"blocks":int(hold.sum()),"p95":values,
                           "relativeImprovement": (1 - values[selected] / values["masterOnly"]) if values else None}
        rows.append({"split":split,"trainingP95":scores,"selected":selected,"bands":bands})
    return rows


alignment_pin = "d5a7ce3df376e01e7b615dc3209ee5c676d3f5d267f5ac7f00bcff291d8b4894"
geometry_receipt = json.loads(read(root / "BKL046-DECam-S12-geometria-master-v528/riscontro.json", alignment_pin))
by_flat = {}
for binding in geometry_receipt["results"]:
    if not all(r["passes"] for r in binding["regions"].values()):
        raise ValueError("Master senza geometria qualificata")
    by_flat.setdefault(binding["flatfil"], []).append(binding["domeMd5"])
if len(by_flat) != 3 or any(len(set(v)) != 2 for v in by_flat.values()):
    raise ValueError("Copertura allineamento incompleta")
masters = root / "BKL046-DECam-S12-provenienza-InstCal-v527"
pin = "b3f7dcbc0264f4fa2799399519c68e79fc6cbd1a6b4ecaa0fd049f77c61af795"
master_receipt = json.loads(read(masters / "acquisizione-master.json", pin))
pipeline_by_visit = {}
for master in master_receipt["records"]:
    if master["flatfil"] not in by_flat or not master["allChecksumsValid"]:
        raise ValueError("Provenienza master difforme")
    path = masters / master["file"]
    raw_scope["verify"](path, master["sha256"])
    with fits.open(path, memmap=False) as image:
        data = image["S12"].data.astype(np.float64)
    if data.shape != (4088, 2040):
        raise ValueError("Dimensioni master inattese")
    grid = np.pad(np.where(np.isfinite(data) & (data > 0), data, np.nan), 4, constant_values=np.nan)
    blocks = grid.reshape(256, 16, 128, 16).transpose(0, 2, 1, 3)
    eligible = np.isfinite(blocks).sum(axis=(2, 3)) >= 231
    model = np.full(eligible.shape, np.nan)
    model[eligible] = np.nanmedian(blocks[eligible], axis=(1, 2))
    for visit in master["visits"]:
        if visit in pipeline_by_visit:
            raise ValueError("Master ambiguo")
        pipeline_by_visit[visit] = model
if set(pipeline_by_visit) != set(visits):
    raise ValueError("Copertura delle pose incompleta")

star_dir = root / "BKL046-DECam-S12-starflat-v530"
star_receipt = json.loads(read(star_dir / "riscontro.json",
    "bbfb1af8de94a6abab51d40ceaf9bf003e202ba94912d5ae038f2b3ac8c566ad"))
extract = star_receipt["extract"]
if not extract["allChecksumsValid"] or star_receipt["boundVisits"] != len(visits):
    raise ValueError("Provenienza star flat difforme")
star_path = star_dir / extract["filename"]
raw_scope["verify"](star_path, extract["sha256"])
with fits.open(star_path, memmap=False) as image:
    ext = image["S12"]
    if ext.header["CCDNUM"] != 23:
        raise ValueError("CCD inatteso")
    pixels = ext.data.astype(np.float64)
if pixels.shape != (4096, 2048):
    raise ValueError("Forma star flat difforme")
valid = np.where(np.isfinite(pixels) & (pixels > 0), pixels, np.nan)
star_designs = {}
for key, orient in {"identity":valid,"flipX":valid[:,::-1],"flipY":valid[::-1,:],
                    "flipXY":valid[::-1,::-1]}.items():
    blocks = orient.reshape(256,16,128,16).transpose(0,2,1,3)
    eligible = np.isfinite(blocks).sum(axis=(2,3)) >= 231
    design = np.full(eligible.shape,np.nan)
    design[eligible] = np.nanmedian(blocks[eligible],axis=(1,2))
    star_designs[key] = design

cases = []
for folder, acquisition_pin, geom_path, geom_pin in sources:
    receipt = json.loads(read(folder / "acquisizione.json", acquisition_pin))
    edge_receipt = json.loads(read(geom_path, geom_pin))
    by_visit = {record["visit"]: record for record in edge_receipt["results"]}
    for info in receipt["records"]:
        key = info["visit"]
        checks = [cell for cell in by_visit[key]["quadrants"] if cell["band"] == [16, 64]]
        if len(checks) != 4 or not all(c["passes"] for c in checks):
            raise ValueError("Geometria non verificata nel dominio della prova")
        path = folder / info["file"]
        raw_scope["verify"](path, info["sha256"])
        head, _, active = raw_scope["raw_active"](path)
        paths = []
        for role in ("sci", "dq"):
            meta = visits[key][role]
            path = obs / meta["file"]
            raw_scope["verify"](path, meta["sha256"])
            paths.append(path)
        with fits.open(paths[0], memmap=False) as image, fits.open(paths[1], memmap=False) as mask:
            for field in ("DATE-OBS", "EXPNUM", "EXPTIME", "OBSID", "FILTER"):
                if image[0].header[field] != head[field]:
                    raise ValueError("Esposizione difforme")
            response = response_map(active, image["S12"].data.astype(np.float32), mask["S12"].data)
        cases.append({"visit": key, "proposal": info["proposal"], "splits":
                      compare(response, pipeline_by_visit[key])})
print(json.dumps({"schema": json.loads(plan)["schema"], "protocolSha256": sha(plan),
                  "results": cases, "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True))
