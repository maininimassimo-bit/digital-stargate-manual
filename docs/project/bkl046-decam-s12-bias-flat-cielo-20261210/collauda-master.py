import json
from pathlib import Path
import runpy
import sys
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
code=runpy.run_path(sys.argv[1])
folder=Path(sys.argv[2])
bias=runpy.run_path(sys.argv[3])
old=runpy.run_path(sys.argv[4])
expected=json.loads((Path(sys.argv[3]).parent/"riscontro.json").read_bytes())["readout"]
selected=json.loads((Path(sys.argv[2])/"acquisizione.json").read_bytes())["records"]
receipt=[{"md5sum":row["archiveMd5"],"ifilter":"r DECam SDSS c0002 6415.0 1480.0","exposure":row["exposureSeconds"]} for row in selected]
zeros, planes, _, _=bias["extract_bias"](Path(sys.argv[5]),np,fits)
results={}
for amp in ("A","B"):
    product, fraction, medians=code["master_flats"](np,fits,bias,folder,receipt,selected,expected,amp,old["bias_maps"](np,zeros,planes,amp)[0])
    assert product.shape==(2,4096,1024) and fraction>.9
    results[amp]={"usableFraction":fraction,"flatMediansAdu":medians}
print(json.dumps({"historicalFlatInputs":len(receipt),"observationalComparisons":False,"maps":results},indent=2))
