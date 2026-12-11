from hashlib import sha256
from io import BytesIO
import json,sys
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor

root,census,dep=map(Path,sys.argv[1:])
sys.path.insert(0,str(dep))
from astropy.io import fits
report=json.loads((root/"preflight.json").read_bytes())
assert report["valid"]==0
g,=[x for x in json.loads(census.read_bytes())["groupsWithCandidate"] if x["target"]=="NGC-1850" and x["program"]==11923]
sources={r["obs_id"]:str(r["obsid"]) for t in g["triplets"] for r in t["rows"]}
want={"obsid":",".join(sorted(sources.values()))}
req=dict(service="Mast.Caom.Products",params=want,format="json",page=1,pagesize=2000)
q=(json.dumps(req,sort_keys=True)+"\n").encode()
with (root/"ngc1850-prodotti-query.json").open("xb") as f:f.write(q)
with urlopen("https://mast.stsci.edu/api/v0/invoke",data=urlencode({"request":q}).encode(),timeout=40) as http:
    raw=http.read(3*1024**2)
p=json.loads(raw)
if p["status"]!="COMPLETE" or p["paging"]["pagesFiltered"]>1:
    raise ValueError("Incomplete exposure-product catalog")
with (root/"ngc1850-prodotti.json").open("xb") as f:f.write(raw)
def inspect(obs):
    found={r["productFilename"]:r for r in p["data"] if r["obs_id"]==obs and r["dataRights"]=="PUBLIC"}
    terminal=dict(obs=obs,products=sorted(found))
    expected=obs+"_flt.fits"
    row=found.get(expected)
    if not row:
        return terminal
    url="https://mast.stsci.edu/api/v0.1/Download/file?"+urlencode({"uri":row["dataURI"]})
    with urlopen(Request(url,headers={"Range":"bytes=0-57599"}),timeout=30) as response:
        raw=response.read(57601)
        if response.status!=206 or len(raw)!=57600 or not raw.startswith(b"SIMPLE  ="):
            raise ValueError(f"Invalid FITS prefix: {obs}")
    with (root/"headers"/f"{obs}-flt.bin").open("xb") as f:
        f.write(raw)
    buf=BytesIO(raw)
    h=fits.Header.fromfile(buf)
    sci=fits.Header.fromfile(buf)
    expected=(obs,11923,"WFC3","UVIS","SCI")
    if (h["ROOTNAME"].lower(),h["PROPOSID"],h["INSTRUME"],h["DETECTOR"],sci["EXTNAME"])!=expected:
        raise ValueError("Unexpected FLT identity")
    keys=("TARGNAME","OBSMODE","SCAN_TYP","FILTER","PCTECORR","FLUXCORR","EXPFLAG","CCDAMP","BINAXIS1","BINAXIS2","APERTURE")
    terminal.update(fltHeader={k:h.get(k) for k in keys},headerSha256=sha256(raw).hexdigest(),url=url)
    return terminal
with ThreadPoolExecutor(max_workers=5) as pool:
    result=list(pool.map(inspect,sorted(sources)))
with (root/"ngc1850-riscontro.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
    f.write("\n")
for r in result:print(r)

