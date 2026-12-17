"""Use separate real A8 and visit-01 FLTs as a positive correlation control."""

import json
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
source_mode = sys.argv[1:2]==["--sources"]
if source_mode:
    sys.argv.pop(1)
raw_a8,archive,runtime,scipy,output = map(Path,sys.argv[1:])
sys.path[:0] = [str(runtime),str(scipy)]
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.signal import fftconvolve


analysis = runpy.run_path(str(ROOT / "allinea.py"))
analysis["region_fit"].__globals__.update(np=np,gaussian_filter=gaussian_filter,
                                          map_coordinates=map_coordinates,fftconvolve=fftconvolve)
if source_mode:
    analysis["checked"](ROOT / "PROTOCOLLO-SORGENTI.md",analysis["SOURCE_PLAN"])
    analysis["region_fit"].__globals__["prepared"] = analysis["sources_only"]
upstream = ROOT.parent / "BKL046-GO9433-A8-Registrazione-20261210"
analysis["checked"](upstream / "registra.py",analysis["ASTRO"])
astro = runpy.run_path(str(upstream / "registra.py"))
load = astro["image"]
load.__globals__.update(np=np,fits=fits,WCS=WCS)
regions = json.loads(analysis["checked"](upstream / "riscontro-0.json",analysis["REG"]))["rows"]
base = archive / "bkl046-ngc104-go9433-fits-v756"
manifest = json.loads(analysis["checked"](base / "fits-manifest.json",astro["MANIFEST"]))
entry, = [item for item in manifest if item["root"]=="j6mf01b0q"]
a8 = load(raw_a8,astro["A8"],1.0,"j6mfa8v8q")
reference = load(base / entry["file"],entry["sha256"],10.0,entry["root"])
region = next(row for row in regions if row["ordinal"]==1071)
result = analysis["region_fit"](region,a8[region["a8Extension"]],reference)
report = {"controlA8Sha256":astro["A8"],"controlTenSecondSha256":entry["sha256"],
          "scientificClosures":0, "control":result}
with output.open("x",encoding="utf-8",newline="\n") as file:
    json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
    file.write("\n")
print(result["qualified"],result["training"],result["heldOut"],result.get("heldOutP90Pixels"))
