"""Verify actual same-CCD geometric coverage on the frozen M20 mask cohort."""
from hashlib import sha256
from pathlib import Path
import json
import sys


def verified(path,digest):
    data = path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "9bd884ec39eb26fb5ef99e1eb58332a511347fdea5f7437932101b0f21d72828"
plan = json.loads(verified(root/"protocollo.json",authority))
archive, transfer, cygnus, wide, sky, previous, runtime, output = map(Path,sys.argv[1:9])
index_pin = sys.argv[9]
index = json.loads(verified(root/"intestazioni.json",index_pin))
if index["protocolSha256"]!=authority:
    raise ValueError("Header protocol differs")
probes = json.loads(verified(root/"probe.json",plan["rangeProbeSha256"]))
by_id = {p["id"]:p for p in index["products"]}
if set(by_id)!={p["id"] for p in probes}:
    raise ValueError("FITS header roster differs")
for science,weight in plan["weights"].items():
    a,b = (by_id[k]["extensions"] for k in (science,weight))
    if {k:v["shape"] for k,v in a.items()} != {k:v["shape"] for k,v in b.items()}:
        raise ValueError("Science-confidence native geometry differs")
    science_url = root/by_id[science]["datalinkXml"]
    verified(science_url,by_id[science]["datalinkSha256"])

screen = json.loads(verified(previous/"riscontro.json",plan["previousScreenSha256"]))
baseline = json.loads(verified(sky/"riscontro.json",plan["skyReceiptSha256"]))
driver = sky/"diagnostica.py"
source = verified(driver,plan["skyEngineSha256"]).decode("utf-8")
env = {"__file__":str(driver)}
saved = sys.argv
try:
    sys.argv = [str(driver),*map(str,(archive,transfer,cygnus,wide,runtime,output))]
    exec(compile(source[:source.index("\nreceipt = ")],str(driver),"exec"),env)
finally:
    sys.argv = saved

np,fits,WCS = (env[k] for k in ("np","fits","WCS"))
centres = env["centres"]+env["step"]/2
zones = env["zones"]
if len(centres)!=154 or env["sky_counts"]!=baseline["skyStrictSectorCounts"]:
    raise ValueError("Sky cohort changed")
missing_coords = set(map(tuple,screen["missingTileCoordinatesXY"]))
missing = np.array([tuple(x) in missing_coords for x in centres])
if len(missing_coords)!=39 or np.count_nonzero(missing)!=39:
    raise ValueError("Original missing coverage changed")
dx,dy = (a.reshape(-1) for a in np.meshgrid(np.array([-24,-12,0,12,24]),np.array([-24,-12,0,12,24])))
ox,oy = env["images"][0][:2]
positions = env["celestial"][0].pixel_to_world(centres[:,0,None]+dx-ox,centres[:,1,None]+dy-oy)


def project(ref):
    product = by_id[ref]
    if product["filter"] not in ("NB_659","r_SDSS"):
        raise ValueError("Unexpected band")
    hits = np.full((len(centres),25),-1,dtype=int)
    for name,item in product["extensions"].items():
        header = fits.Header.fromstring(item["header"],sep="\n")
        x,y = WCS(header).celestial.world_to_pixel(positions)
        finite = np.isfinite(x)&np.isfinite(y)
        px,py = np.rint(np.where(finite,x,0)),np.rint(np.where(finite,y,0))
        h,w = item["shape"]
        inside = finite&(px>=0)&(py>=0)&(px<w)&(py<h)
        if np.any((hits>=0)&inside):
            raise ValueError(f"Overlapping native reference CCDs: {ref}")
        hits[inside] = int(name.split("#")[1])
    return hits


coverage = {ref:project(ref) for ref in plan["weights"]}
candidates = []
for ha,red in plan["pairs"]:
    cross = (coverage[ha]>=0)&(coverage[red]>=0)
    common = cross&(coverage[ha]==coverage[red])
    row = {"ha":ha,"r":red,"strictSameChipAddedTilesXY":[]}
    for mode,support in (("nativeAnyChip",cross),("nativeSameChip",common)):
        covered = support.sum(axis=1)>=20
        added = covered&missing
        union = covered|~missing
        counts = np.bincount(zones[union],minlength=4).tolist()
        row[mode] = {"addedCells":int(added.sum()),"unionCells":int(union.sum()),"unionSectors":counts,
                     "supportCouldQualify":bool(union.sum()>=124 and min(counts)>=24)}
        if mode=="nativeSameChip":
            row["strictSameChipAddedTilesXY"] = centres[added].astype(int).tolist()
    candidates.append(row)

receipt = {"schema":plan["schema"],"protocolSha256":authority,"headerIndexSha256":index_pin,
           "nativeImageConfidenceExtensionMatches":96,"currentMeasuredCells":int((~missing).sum()),
           "candidatePairs":candidates,"geometryOnly":True,"confidencePixelsRead":False,
           "maskApplied":False,"nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(receipt,sort_keys=True,indent=2,allow_nan=False)+"\n")

