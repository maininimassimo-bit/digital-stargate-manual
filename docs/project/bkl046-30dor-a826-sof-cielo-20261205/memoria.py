"""Compute a shape-based allocation subtotal from the pinned ESO log and real IFUs."""
from hashlib import sha256
import json
from pathlib import Path
import math
import re
import sys

log,inputs,output=map(Path,sys.argv[1:])
raw=log.read_bytes()
digest=sha256(raw).hexdigest()
if digest!="c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39":
    raise ValueError("Unexpected original ESO log")
matches=re.findall(r"(?m)^\[MUSE\.2014-08-19T08:39:12\.569_sky\.rblog\].*?Output cube size (\d+) x (\d+) x (\d+) \(fit to data\)",raw.decode())
if len(matches)!=1:
    raise ValueError("Historical sky cube shape ambiguous")
shape=list(map(int,matches[0]))
voxels=math.prod(shape)
s=json.loads(inputs.read_bytes())
if not 0<s["verifiedIfus"]<=24:
    raise ValueError("Missing real IFU sizes")
estimate_rows=round(24*s["verifiedPixelRows"]/s["verifiedIfus"])
sizes=dict(pixelTableEstimatedBytes=28*estimate_rows,
           cubeDataStatDqBytes=12*voxels,
           denseGridInt32Bytes=4*voxels,denseGridInt64Bytes=8*voxels)
report=dict(historicalLogSha256=digest,skyGridXYZ=shape,gridVoxels=voxels,verifiedIfus=s["verifiedIfus"],
            extrapolatedPixelRows=estimate_rows,bytes=sizes,
            simultaneousAllocationSubtotalInt32Bytes=sizes["pixelTableEstimatedBytes"]+16*voxels,
            simultaneousAllocationSubtotalInt64Bytes=sizes["pixelTableEstimatedBytes"]+20*voxels,
            collapseAlternativeOmittedCubeBytes=12*voxels,
            caveats=["Estimated rows extrapolated from available IFUs",
                     "Historical output shape assumed for the native comparison",
                     "Subtotal excludes allocation overhead, neighbour lists, masks and temporary arrays",
                     "MUSE_COLLAPSE_PIXTABLE takes a different numerical path and requires a separate equivalence check"])
with output.open("x",encoding="utf-8") as file:
    json.dump(report,file,indent=2,sort_keys=True)
print(json.dumps(report,sort_keys=True))
