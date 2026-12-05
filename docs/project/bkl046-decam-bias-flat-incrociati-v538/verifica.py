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

bias_root = root / "BKL046-DECam-S12-provenienza-bias-v534"
bias_receipt = json.loads(read(bias_root/"acquisizione-bias.json",
    "7a8351c3b5f1488553d41bdfdf514988060b87b80bb4f2ae350460db013c7df0"))
bias_geometry = root / "BKL046-DECam-S12-geometria-bias-media10-v536/riscontro.json"
qualified = json.loads(read(bias_geometry,
    "aa9570ca8c483f01e8aef1cf8bb54728ac01c448804776f6907248fa0d679f5a"))
registered = {item["biasfil"] for item in qualified["results"]
              if all(cell["passes"] and tuple(cell["winner"][k] for k in ("dx","dy","flipX","flipY")) == (4,4,False,False)
                     for cell in item["regions"].values())}
bias_by_visit = {}
for item in bias_receipt["records"]:
    if item["biasfil"] not in registered or not item["allChecksumsValid"]:
        raise ValueError("Bias non registrato")
    for visit in item["visits"]:
        if visit in bias_by_visit:
            raise ValueError("Bias non univoco")
        bias_by_visit[visit] = item
if set(bias_by_visit) != set(visits):
    raise ValueError("Copertura bias difforme")


bias_membership = json.loads(read(
    root/"BKL046-DECam-S12-geometria-bias-v535/ingressi.json",
    "52658867814e7a51e453b653a1093e1a62bbf7a46da0d1cc45566890f811129f"))
flat_membership = json.loads(read(
    root/"BKL046-DECam-S12-ingressi-master-v529/riscontro-ingressi.json",
    "0b3b56956db483855b591524512a154c1713682a849bd34addc2cd6b76f09890"))
night_names = {"CAL21B_20210905":"2020B-0253", "DEC21A_20210305":"2021A-0244",
               "DEC21A_DB20210415":"2021A-0923"}
bias_names = {}
for group in bias_membership["masters"]:
    label, = (value for prefix,value in night_names.items() if group["biasfil"].startswith(prefix+"_"))
    bias_names[label] = set(group["declared"])
flats = {r["scienceProgram"]:r for r in flat_membership["masters"]}
for label, names in bias_names.items():
    for other in set(bias_names)-{label}:
        used = {row["archiveMd5"] for row in flats[label]["inputIdentities"]}
        if names & bias_names[other] or used.intersection(flats[other]["selectedV521Inputs"]):
            raise ValueError("Ingressi condivisi tra notti")
maps = {}
for group in bias_receipt["records"]:
    label, = (value for prefix,value in night_names.items() if group["biasfil"].startswith(prefix+"_"))
    path = bias_root/group["file"]
    raw_scope["verify"](path,group["sha256"])
    with fits.open(path,memmap=False) as image:
        ext=image["S12"]
        if ext.data.shape!=(4088,2040) or ext.header["CCDNUM"]!=23:
            raise ValueError("Identita bias difforme")
        maps[label]=ext.data.astype(np.float32)

def score(active, science, quality, master, label):
    ys, xs = np.meshgrid(np.arange(16, 4080, 4), np.arange(16, 2032, 4), indexing="ij")
    y, x = ys.ravel(), xs.ravel()
    ys, xs = y-1, x-1
    target = lap(science)[ys,xs].astype(np.float64)
    measured = lap(active)[y,x].astype(np.float64)
    def subtract(bias):
        u,v=y-4,x-4
        mapped=4*bias[u,v]-bias[u-1,v]-bias[u+1,v]-bias[u,v-1]-bias[u,v+1]
        return measured-mapped
    sampled = lambda image:image[y//16,x//16]
    corrected=subtract(maps[label])
    flat=sampled(master)
    predictions={"scalarOnly":measured,"appliedBias":corrected,"appliedFlat":measured/flat,
                 "appliedBoth":corrected/flat}
    for other in sorted(set(maps)-{label}):
        reduced=subtract(maps[other])
        alt=sampled(flat_scope["averages"][other])
        predictions[f"otherBias/{other}"]=reduced
        predictions[f"otherFlat/{other}"]=measured/alt
        predictions[f"otherBoth/{other}"]=reduced/alt

    valid=np.isfinite(target) & (np.abs(measured)>=5) & (active[y,x]>0) & (active[y,x]<30000)
    for dy,dx in ((0,0),(1,0),(-1,0),(0,1),(0,-1)):
        valid &= quality[ys+dy,xs+dx] == 0
    ratios={}
    for key, predicted in predictions.items():
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio=target/predicted
        valid &= np.isfinite(ratio) & (ratio>0)
        ratios[key]=ratio
    distance=np.minimum.reduce([y,4096-y,x,2048-x])
    central=distance>=256
    corner=(np.minimum(y,4096-y)<96)&(np.minimum(x,2048-x)<96)
    edge=(distance>=16)&(distance<64)&~corner
    parity=((y//256)+(x//256))%2
    contrast={"low":np.abs(measured)<50,"high":np.abs(measured)>=50}
    rows=[]
    for split in (0,1):
        err={}
        for name,ratio in ratios.items():
            error=np.zeros_like(ratio)
            for half in (x<1024,x>=1024):
                train=valid&central&(parity==split)&half
                if int(train.sum())<100:
                    raise ValueError("Supporto di fit insufficiente")
                scale=float(np.median(ratio[train]))
                error[half]=ratio[half]/scale-1
            err[name]=error
        strata={}
        for label,region in {"edge-16-64":edge,"center":central&(parity!=split)}.items():
            for strength,band in contrast.items():
                hold=region&band&valid
                n=int(hold.sum())
                strata[f"{label}/{strength}"]={"points":n,"p95":{
                    name:float(np.quantile(np.abs(values[hold]),.95)) for name,values in err.items()} if n>=100 else None}
        rows.append({"split":split,"strata":strata})
    return rows


cases=[]
for folder, acquisition_pin, geom_path, geom_pin in sources:
    receipt=json.loads(read(folder/"acquisizione.json",acquisition_pin))
    edge_receipt=json.loads(read(geom_path,geom_pin))
    by_visit={r["visit"]:r for r in edge_receipt["results"]}
    for info in receipt["records"]:
        key=info["visit"]
        checks=[cell for cell in by_visit[key]["quadrants"] if cell["band"]==[16,64]]
        if len(checks)!=4 or not all(c["passes"] for c in checks):
            raise ValueError("Geometria raw/InstCal non qualificata")
        path=folder/info["file"]
        raw_scope["verify"](path,info["sha256"])
        head,_,active=raw_scope["raw_active"](path)
        paths=[]
        for role in ("sci","dq"):
            meta=visits[key][role]
            path=obs/meta["file"]
            raw_scope["verify"](path,meta["sha256"])
            paths.append(path)
        bias_meta=bias_by_visit[key]
        path=bias_root/bias_meta["file"]
        raw_scope["verify"](path,bias_meta["sha256"])
        with fits.open(paths[0],memmap=False) as image, fits.open(paths[1],memmap=False) as mask, fits.open(path,memmap=False) as bias:
            for field in ("DATE-OBS","EXPNUM","EXPTIME","OBSID","FILTER"):
                if image[0].header[field]!=head[field]:
                    raise ValueError("Esposizione difforme")
            if image["S12"].header["BIASFIL"]!=bias_meta["biasfil"] or bias["S12"].data.shape!=(4088,2040):
                raise ValueError("Identita bias difforme")
            scores=score(active,image["S12"].data.astype(np.float32),mask["S12"].data,
                         pipeline_by_visit[key],info["proposal"])
        cases.append({"visit":key,"proposal":info["proposal"],"splits":scores})
print(json.dumps({"schema":json.loads(plan)["schema"],"protocolSha256":sha(plan),
                  "results":cases,"nativeStarted":False,"scientificClosure":False},
                 indent=2,sort_keys=True))
