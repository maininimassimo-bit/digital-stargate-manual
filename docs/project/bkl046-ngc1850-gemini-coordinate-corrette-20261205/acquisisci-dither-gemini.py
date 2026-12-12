"""Acquire four adjacent GMOS raw exposures for a slit-dither control."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import urllib.request

root=Path(sys.argv[1])
sys.path.insert(0,sys.argv[2])
from astropy.io import fits

positions=json.loads((root/"fenditura-gemini.json").read_bytes())
selected=[row for row in positions["observations"] if not row["nominalSlitIntersects"]]
if {row["file"] for row in selected}!={"S20241228S0086","S20241228S0087","S20241228S0090","S20241228S0091"}:
    raise ValueError("Unexpected coverage-qualified header set")
def acquire(row):
    name=row["file"]
    if re.fullmatch(r"S\d{8}S\d{4}",name) is None:
        raise ValueError("Unexpected CADC file identifier")
    url=f"https://ws.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/data/pub/GEMINI/{name}.fits"
    unfinished=root/(name+".fits-incomplete")
    checksum=sha256()
    size=0
    with urllib.request.urlopen(url,timeout=40) as response, unfinished.open("xb") as file:
        for part in iter(lambda:response.read(1024**2),b""):
            size+=len(part)
            if size>128*1024**2:
                raise ValueError(f"{name}: FITS exceeds the approved input scale")
            checksum.update(part)
            file.write(part)
    with fits.open(unfinished,memmap=True) as hdus:
        hdus.verify("exception")
        primary=hdus[0].header
        if primary["DATALAB"]!=row["dataset"] or primary["OBJECT"]!="NGC 1850" or primary["OBSTYPE"]!="OBJECT":
            raise ValueError("Downloaded exposure identity differs")
        if len(hdus)!=13 or any(len(h.shape)!=2 for h in hdus[1:]):
            raise ValueError("GMOS detector extension count or shape differs")
    dest=root/(name+".fits")
    unfinished.rename(dest)
    return {"file":dest.name,"bytes":size,"sha256":checksum.hexdigest(),"url":url,"dataset":row["dataset"],
            "detectorExtensions":12,"wavelengthCalibrated":False,"scienceExtractionVerified":False}
with ThreadPoolExecutor(max_workers=2) as pool:
    results=list(pool.map(acquire,selected))
with (root/"grezzi-gemini-dither.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(results,out,indent=2,sort_keys=True)
    out.write("\n")
print(json.dumps(results))