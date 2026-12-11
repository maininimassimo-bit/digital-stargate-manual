"""Diagnose M20 mask attrition in sky and detector coordinates on matched tiles."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import sys


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "537cdbfcbacd93aed267f725fca9e507c7c5e0db9ae3d01e32c3bb1b550ef814"
plan = json.loads(verified(root / "protocollo.json", authority))
archive, transfer, cygnus, previous, runtime, output = map(Path, sys.argv[1:])
driver = previous / "misura.py"
source = verified(driver, plan["wideEngineSha256"]).decode("utf-8")
baseline = json.loads(verified(previous / "riscontro.json", plan["wideReceiptSha256"]))
env = {"__file__": str(driver)}
original_argv = sys.argv
try:
    sys.argv = [str(driver), *map(str,(archive,transfer,cygnus,runtime,output))]
    exec(compile(source[:source.index("\n\ndef coverage(images):")], str(driver), "exec"), env)
finally:
    sys.argv = original_argv

np, fits = env["np"], env["env"]["fits"]
from astropy.wcs import WCS

images, nights, step, threshold = (env[key] for key in ("wide","nights","step","threshold"))
records = {r["referenceId"]:r for r in env["wide_manifest"]["inputs"] if r["role"] == "science"}
celestial = []
for night in nights:
    record = records[night]
    data = verified(env["wide_root"]/"ritagli"/record["path"],record["sha256"])
    celestial.append(WCS(fits.getheader(BytesIO(data))).celestial)
x0,y0 = (max(v[i] for v in images) for i in (0,1))
x1,y1 = (min(v[i] for v in images) for i in (2,3))
tiles = [(x,y) for y in range((y0+step-1)//step*step,y1-step+1,step)
              for x in range((x0+step-1)//step*step,x1-step+1,step)]
dy,dx = np.indices((step,step))
stats = {frame:[] for frame in ("detector","sky")}
source_only = {frame:[] for frame in stats}
shared = []
max_reverse = 0.0
ref_x,ref_y = images[0][:2]
for start in range(0,len(tiles),24):
    chunk = np.array(tiles[start:start+24])
    x = chunk[:,0,None,None]+dx
    y = chunk[:,1,None,None]+dy
    world = celestial[0].pixel_to_world_values(x-ref_x,y-ref_y)
    sky_support = np.ones(len(chunk), dtype=bool)
    words = {frame:[] for frame in stats}
    finite = {frame:[] for frame in stats}
    for model,(a,b,_,_,sci,dq) in zip(celestial,images,strict=True):
        p,q = model.world_to_pixel_values(*world)
        if not np.all(np.isfinite(p)&np.isfinite(q)):
            raise ValueError("Invalid sky projection")
        # Check the celestial transforms before rounding to the nearest native pixel.
        check_x,check_y = celestial[0].world_to_pixel_values(*model.pixel_to_world_values(p[:,::8,::8],q[:,::8,::8]))
        error = np.hypot(check_x-(x-ref_x)[:,::8,::8],check_y-(y-ref_y)[:,::8,::8])
        max_reverse = max(max_reverse,float(error.max()))
        ia,ib = np.rint(p).astype(int),np.rint(q).astype(int)
        inside = (ia>=0)&(ib>=0)&(ia<dq.shape[1])&(ib<dq.shape[0])
        sky_support &= inside.all(axis=(1,2))
        ia,ib = np.clip(ia,0,dq.shape[1]-1),np.clip(ib,0,dq.shape[0]-1)
        for label,(xx,yy) in (("sky",(ia,ib)),("detector",(x-a,y-b))):
            words[label].append(dq[yy,xx].astype(np.uint16))
            finite[label].append(np.isfinite(sci[yy,xx]))
    shared.extend(sky_support.tolist())
    for frame in stats:
        joint = np.bitwise_or.reduce(words[frame])
        finite_all = np.logical_and.reduce(finite[frame])
        row = np.column_stack([np.mean(finite_all & ((joint & (65535 ^ rule["ignoredBits"])) == 0),axis=(1,2))
                               for rule in plan["maskRules"]])
        if np.any(row[:,1] < row[:,0]):
            raise ValueError("Diagnostic rule reduced support")
        stats[frame].extend(row.tolist())
        source_only[frame].extend(np.mean(finite_all & ((joint & (65535 ^ 2050)) == 0) & (joint != 0),
                                          axis=(1,2)).tolist())
if max_reverse > .001 or not any(shared):
    raise ValueError("Sky round-trip or common geometry verification failed")


def summary(rows, source):
    rows = np.array(rows)
    return {"cells": len(rows),
            "rules": [{"rule": r["name"],"cellsPassing": int(np.count_nonzero(values>=threshold)),
                       "commonFractionMedian": float(np.median(values)),
                       "commonFractionMaximum": float(values.max())}
                      for r,values in zip(plan["maskRules"],rows.T,strict=True)],
            "medianFractionLostSolelyToSourceFlags":float(np.median(source))}


detector_all = summary(stats["detector"],source_only["detector"])
expected = baseline["wide1800"]
if detector_all["cells"] != expected["coverage"]["fullyCoveredCells"] or detector_all["rules"][0]["cellsPassing"] != expected["primary"]["commonCells"]:
    raise ValueError("Detector baseline differs")
np.testing.assert_equal(detector_all["rules"][0]["commonFractionMedian"],
                        expected["coverage"]["commonGoodFractionPercentiles"][2])
common = {frame:summary(np.array(stats[frame])[shared],np.array(source_only[frame])[shared]) for frame in stats}
sky_strict = np.array(stats["sky"])[:,0] >= threshold
centres = np.array(tiles)[np.array(shared) & sky_strict]
offset = centres - np.median(centres,axis=0)
zones = (offset[:,0]>=0).astype(int) + 2*(offset[:,1]>=0).astype(int)
sky_counts = np.bincount(zones,minlength=4).tolist()
if sum(sky_counts) != common["sky"]["rules"][0]["cellsPassing"]:
    raise ValueError("Sky diagnostic sector accounting differs")
receipt = {"skyStrictSectorCounts":sky_counts,"schema":plan["schema"],"protocolSha256":authority,"nights":nights,
           "detectorAll":detector_all,"detectorAndSkyCommon":common,"maxWcsRoundTripPx":max_reverse,
           "detectorBaselineExact":True,"backgroundModelFitted":False,"nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + "\n")

