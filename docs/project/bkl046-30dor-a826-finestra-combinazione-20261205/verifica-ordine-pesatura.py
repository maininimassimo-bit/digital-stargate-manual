"""Bind A826 combine inputs to historical ordering and raw exposure metadata."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tarfile

root,runtime,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits


def pinned(path,expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"Different content: {path.name}")
    return data


logpin="c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
log=pinned(root/"BKL046-30Dor-A826-origine-e-archivio-20261204/pipeline-A826.log",logpin).decode()
sourcepin="c74a958eb3c02b3e209dcecff63700db557d2f3fd186a64d9b3df4aa5054c658"
source=root/"BKL046-30Dor-A826-scipost-ingressi-20261205/cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz"
from io import BytesIO
with tarfile.open(fileobj=BytesIO(pinned(source,sourcepin)),mode="r:xz") as code:
    files={leaf:code.extractfile("muse-2.8.7/"+leaf).read()
           for leaf in ("muse/muse_wcs.c","muse/muse_xcombine.c","recipes/muse_scipost.c",
                        "muse/muse_pixtable.c","recipes/muse_exp_combine.c")}
def require(leaf,strings):
    for text in strings:
        if text.encode() not in files[leaf]:
            raise ValueError(f"Model differs in {leaf}: {text}")
require("muse/muse_wcs.c",['MUSE_PIXTABLE_XPOS, "rad"', 'MUSE_PIXTABLE_XPOS, "deg"'])
require("muse/muse_xcombine.c",["MUSE_PIXTABLE_WCS_NATSPH","exptime / exptime0"])
require("recipes/muse_scipost.c",['strstr(aParams->save, "individual")',
                                 "MUSE_TAG_PIXTABLE_REDUCED","MUSE_TAG_PIXTABLE_POSITIONED"])
require("muse/muse_pixtable.c",["MUSE_ORIGIN_SHIFT_IFU     6","muse_pixtable_compute_limits"])
require("recipes/muse_exp_combine.c",["muse_xcombine_tables(pixtables, offsets)",
                                     "muse_postproc_cube_load_output_wcs"])
history=[line for line in log.splitlines() if line.startswith("[MUSE.2014-08-19T09:10:05.503_tpl.rblog]")]
parse_sof=re.compile(r"SOF_CONTENT\s+\S*/r\.(MUSE\.[\dT:.-]+)_pst_0002\.fits\s+(\S+)\s+CALIB")
sof_lines=[line for line in history if "SOF_CONTENT" in line]
order=[parse_sof.search(line).groups() for line in sof_lines if parse_sof.search(line)]
wcs=[(float(row[1]),float(row[2])) for line in history if (
     row:=re.search(r"Adapting WCS to RA/DEC=([-\d.]+)/([-\d.]+) deg",line))]
if len(order)!=4 or len(sof_lines)!=4 or len(wcs)!=4 or any(tag!="PIXTABLE_REDUCED" for _,tag in order):
    raise ValueError("Historical inputs or pointing sequence differ")
if sum("4 tables to be weighted using EXPTIME." in line for line in history)!=1:
    raise ValueError("Historical weighting is ambiguous")
records=json.loads((root/"BKL046-30Dor-A826-scibasic-quattro-pose-20261205/ingressi-statici.json").read_bytes())["assets"]
rows=[]
for i,((raw,_),(ra,dec)) in enumerate(zip(order,wcs,strict=True),start=1):
    record=records[raw+".fits"]["source"]
    path=root/record["path"]
    if path.stat().st_size!=record["bytes"]:
        raise ValueError(f"Unexpected archived size: {raw}")
    h=fits.getheader(path)
    if h["ARCFILE"] not in (raw+".fits",raw+".fits.fz") or abs(float(h["RA"])-ra)>.000002 or abs(float(h["DEC"])-dec)>.000002:
        raise ValueError(f"Historical pointing and raw header disagree: {raw}")
    rows.append({"stage":f"muse_scipost#{i}","raw":raw,"rawManifestSha256":record["sha256"],
                 "rawHeaderSha256":sha256(h.tostring().encode("ascii")).hexdigest(),
                 "raDecDeg":[float(h["RA"]),float(h["DEC"])],"historicalWcsDeg":[ra,dec],
                 "exptimeSeconds":float(h["EXPTIME"])})
for row in rows:
    row["relativeExposureWeight"]=row["exptimeSeconds"]/rows[0]["exptimeSeconds"]
report={"historySha256":logpin,"sourceTarSha256":sourcepin,
        "sourceFilesSha256":{leaf:sha256(data).hexdigest() for leaf,data in files.items()},
        "rawInputOrder":rows,"historicalSofContainsOffsetList":False,
        "historicalSofContainsOutputWcs":False,
        "candidateNeedsFixedOutputWcsForWindowComparison":True,
        "combineInputStorageCoordinates":"native spherical, rad",
        "scope":"historical log, archived raw headers and candidate MUSE 2.8.7 source",
        "scientificEquivalenceVerified":False}
with out.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(report,stream,sort_keys=True,indent=2)
    stream.write("\n")
print(json.dumps([row["exptimeSeconds"] for row in rows]))