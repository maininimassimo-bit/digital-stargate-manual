"""Choose a geometrically complementary VPHAS+ pair on the frozen M20 evaluation tiles."""
from csv import DictReader
from hashlib import sha256
from pathlib import Path
import json
import sys


def verified(path,digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "6798669946604120b893655a8db028e81605992832906995a60cec16a6b134df"
plan = json.loads(verified(root/"protocollo.json",authority))
archive, transfer, cygnus, wide, masks, prediction, protection, shassa, vphas, eso, runtime, output = map(Path,sys.argv[1:])
driver = vphas/"misura.py"
source = verified(driver,plan["vphasEngineSha256"]).decode("utf-8")
baseline = json.loads(verified(vphas/"riscontro.json",plan["vphasResultSha256"]))
env = {"__file__":str(driver)}
saved = sys.argv
try:
    sys.argv = [str(driver),*map(str,(archive,transfer,cygnus,wide,masks,prediction,protection,shassa,runtime,output))]
    exec(compile(source[:source.index("\nrules = []")],str(driver),"exec"),env)
finally:
    sys.argv = saved

np,qualified,selected,centres = (env[k] for k in ("np","qualified","selected","centres"))
sector = env["pred"]["sector"]
if (int(qualified.sum()) != baseline["rankableCells"] or env["sectors"] != baseline["rankableSectorCounts"]
        or env["qualifies"] != baseline["referenceSupportQualified"] or len(centres) != baseline["cells"]):
    raise ValueError("Measured reference baseline differs")
missing = ~qualified
weak = set(np.flatnonzero(np.array(env["sectors"])<24))
rows = list(DictReader(verified(eso/"result.csv",plan["esoCatalogSha256"]).decode("utf-8-sig").splitlines()))
reader = {"__file__":str(eso/"copertura.py")}
exec(compile(verified(eso/"copertura.py",plan["footprintReaderSha256"]),reader["__file__"],"exec"),reader)
if len(rows)!=45 or len({r["dp_id"] for r in rows})!=45:
    raise ValueError("ESO snapshot roster changed")
from astropy.coordinates import FK5
from astropy.time import Time

coords = env["positions"][selected].transform_to(FK5(equinox=Time("J2000")))
ra,dec = coords.ra.deg,coords.dec.deg
footprints = {}
for row in rows:
    region = reader["parse_region"](row["s_region"])
    present = np.zeros(ra.shape,dtype=bool)
    for polygon in region:
        vertices = np.asarray(polygon).reshape(4,2)
        edges = np.roll(vertices,-1,axis=0)-vertices
        orient = (edges[:,0,None,None]*(dec-vertices[:,1,None,None])
                  -edges[:,1,None,None]*(ra-vertices[:,0,None,None]))
        present |= (orient>=0).all(axis=0)|(orient<=0).all(axis=0)
    footprints[row["dp_id"]] = present

candidates = []
for ha in (r for r in rows if r["filter"]=="NB_659"):
    for red in (r for r in rows if r["filter"]=="r_SDSS"):
        aid,rid = ha["dp_id"],red["dp_id"]
        minutes = abs(float(ha["t_min"])-float(red["t_min"]))*1440
        both = footprints[aid]&footprints[rid]
        if minutes>115 or not both.any():
            continue
        possible = both.sum(axis=1)>=20
        added = possible&missing
        union = possible|qualified
        bysector = np.bincount(sector[union],minlength=4).tolist()
        added_bysector = np.bincount(sector[added],minlength=4).tolist()
        candidates.append({"ha":aid,"r":rid,"gapMinutes":minutes,"separateFromCurrent":aid!=plan["currentPair"][0]
                           and rid!=plan["currentPair"][1],"isCurrent": [aid,rid]==plan["currentPair"],
                           "candidateGeometryCells":int(possible.sum()),"addedCellsUpperBound":int(added.sum()),
                           "unionCellsUpperBound":int(union.sum()),"unionSectorsUpperBound":bysector,
                           "addedInDeficientSectors":sum(added_bysector[i] for i in weak),
                           "unionCouldMeetSupport":bool(union.sum()>=124 and min(bysector)>=24),
                           "sampleSizeKB":[int(ha["access_estsize"]),int(red["access_estsize"])]})
candidates.sort(key=lambda c:(c["isCurrent"],not c["unionCouldMeetSupport"],-c["addedCellsUpperBound"],
                              -c["addedInDeficientSectors"],c["gapMinutes"],c["ha"],c["r"]))
best = candidates[0]
if best["isCurrent"]:
    raise ValueError("No alternate candidates evaluated")
report = {"schema":plan["schema"],"protocolSha256":authority,"currentMeasuredCells":int(qualified.sum()),
           "currentMeasuredSectorCounts":env["sectors"],"missingTileCoordinatesXY":centres[missing].astype(int).tolist(),
           "geometryOnly":True,"newConfidenceFilesVerified":False,"candidates":candidates,"selectedCandidate":best,
           "maskApplied":False,"nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")

