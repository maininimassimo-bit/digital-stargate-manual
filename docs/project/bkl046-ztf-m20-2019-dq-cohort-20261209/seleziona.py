"""Select a 2019 M20 cohort solely on detector geometry and joint DQ."""
from csv import DictReader
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json
import sys


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "403a54f72472deb2c25c1fea1e41c176f028df5893ff663bb64c59bba35efcd6"
plan = json.loads(verified(root / "protocollo.json", authority))
archive, cygnus, runtime, output = map(Path, sys.argv[1:])
loader = archive / "BKL046-M20-Visite-Archiviate-2019-20261207" / "verifica.py"
load_env = {"__file__": str(loader), "__name__": "pinned_loader"}
exec(compile(verified(loader, plan["archiveLoaderSha256"]), str(loader), "exec"), load_env)
engine = cygnus / "analizza.py"
source = verified(engine, plan["replayEngineSha256"]).decode("utf-8")
tools = {"__file__": str(engine)}
saved = sys.argv
try:
    sys.argv = [str(engine), str(runtime)]
    exec(compile(source[:source.index("\nsensitivity_pin = ")], str(engine), "exec"), tools)
finally:
    sys.argv = saved

np, fits = tools["np"], tools["fits"]
from astropy.wcs import WCS

refs, assets = load_env["roster"](archive)
csv = verified(root / "metadati-IRSA.csv", plan["metadataSha256"]).decode("utf-8")
rows = list(DictReader(csv.splitlines()))
if sorted(r["filefracday"] for r in rows) != refs or len({n[:8] for n in refs}) != len(refs):
    raise ValueError("Incomplete metadata or visits share UTC date")
metadata = {m["filefracday"]: m for m in rows}
images = {}
origins = []
for ref in refs:
    science, dq, _, header, align = load_env["aligned"](archive, assets, ref, np, fits, WCS)
    row = metadata[ref]
    if (row["field"],row["ccdid"],row["qid"],row["filtercode"],float(row["exptime"]),header["BUNIT"]) != (
            "282","8","1","zr",30.0,"Data Value") or abs(header["OBSJD"]-float(row["obsjd"])) > 1e-8:
        raise ValueError(f"Unexpected identity, units or detector: {ref}")
    fits_keys = ("CRVAL1","CRVAL2","CD1_1","CD1_2","CD2_1","CD2_2")
    csv_keys = ("crval1","crval2","cd11","cd12","cd21","cd22")
    np.testing.assert_allclose([header[k] for k in fits_keys], [float(row[k]) for k in csv_keys],
                               rtol=0, atol=1e-8)
    offset = np.array([float(row[k.lower()])-header[k] for k in ("CRPIX1","CRPIX2")])
    rounded = np.rint(offset).astype(int)
    np.testing.assert_allclose(offset, rounded, rtol=0, atol=1e-6)
    x,y = map(int,rounded + np.array(align["scienceOrigin"]))
    height,width = science.shape
    if min(x,y) < 0 or y+height > 3080 or x+width > 3072 or science.shape != dq.shape:
        raise ValueError(f"Outside verified detector bounds: {ref}")
    images[ref] = (x,y,x+width,y+height,science,dq)
    origins.append({"night":ref,"originXY":[x,y],"shapeYX":[height,width],
                    "scienceSha256":assets[ref,"sciimg"][1],"maskSha256":assets[ref,"mskimg"][1]})

step = tools["plan"]["cellPx"]
threshold = tools["plan"]["minGood"]
ny, nx = 3080//step, 3072//step
packed = {}
for ref,(x,y,x1,y1,_,dq) in images.items():
    first_x,first_y = ((v+step-1)//step*step for v in (x,y))
    last_x,last_y = (v//step*step for v in (x1,y1))
    w,h = (last_x-first_x)//step,(last_y-first_y)//step
    good = dq[first_y-y:last_y-y,first_x-x:last_x-x] == 0
    tiled = good.reshape(h,step,w,step).transpose(0,2,1,3).reshape(h,w,step*step)
    grid = np.zeros((ny,nx,step*step//8),dtype=np.uint8)
    grid[first_y//step:last_y//step,first_x//step:last_x//step] = np.packbits(tiled,axis=2)
    packed[ref] = grid


def mask_selection(refset):
    joint = np.bitwise_and.reduce([packed[ref] for ref in refset])
    counts = np.bitwise_count(joint).sum(axis=2)
    ys,xs = np.nonzero(counts >= threshold*step*step)
    count = len(xs)
    sector_counts = [0]*4
    if count:
        sectors = (xs >= np.median(xs)).astype(int) + 2*(ys >= np.median(ys)).astype(int)
        sector_counts = np.bincount(sectors,minlength=4).tolist()
    eligible = count >= tools["plan"]["minCells"] and min(sector_counts) >= tools["plan"]["minPerSector"]
    return {"visits":list(refset),"dqCells":count,"sectorCounts":sector_counts,"eligibleByDQ":eligible},xs,ys


ledger = [mask_selection(row)[0] for row in combinations(refs,4)]
ledger.sort(key=lambda result: (not result["eligibleByDQ"], -result["dqCells"], result["visits"]))
best = ledger[0]
if best["eligibleByDQ"]:
    pair = best["visits"]
    tools["plan"]["pairs"] = [pair[:2],pair[2:]]
    cells = tools["detector_cells"]([images[n] for n in pair])
    _,xs,ys = mask_selection(pair)
    expected_xy = np.column_stack((xs,ys))*step + step/2
    np.testing.assert_array_equal(cells[cells[:,2]>=threshold,:2],expected_xy)
    primary = tools["cohort"](cells,threshold)
    if primary["status"] != "MEASURED":
        raise ValueError("Inherited primary did not agree with selection")
else:
    primary = {"status":"NO_COMBINATION_MEETS_FROZEN_SUPPORT","modelFitted":False}
report = {"schema":plan["schema"],"protocolSha256":authority,"roster":origins,
          "candidateCount":len(ledger),"eligibleByDqCount":sum(r["eligibleByDQ"] for r in ledger),
          "selectionUsesPixelIntensities":False,"bestByDQ":best,"allCombinations":ledger,
          "primary":primary,"nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n")

