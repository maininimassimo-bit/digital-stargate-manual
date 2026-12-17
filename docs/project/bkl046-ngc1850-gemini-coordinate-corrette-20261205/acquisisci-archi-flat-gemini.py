"""Acquire the public GMOS flats and arcs in the same nighttime sequence."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

root=Path(sys.argv[1])
sys.path.insert(0,sys.argv[2])
from astropy.io import fits

raw=(root/"gmoss-night-calibrations.vot").read_bytes()
if sha256(raw).hexdigest()!="a42b754dfec435c6d508bd7ea880387a61c9cb8470f6ed2e4474432a69dfdbd4":
    raise ValueError("Unexpected calibration search result")
table=ET.fromstring(raw).find(".//{*}TABLE")
fields=[entry.attrib["name"] for entry in table.findall("{*}FIELD")]
to_read={}
for row in table.findall(".//{*}TR"):
    item=dict(zip(fields,[x.text for x in row],strict=True))
    if item["observationID"].startswith("GS-2024B-Q-401-51-") and item["type"] in {"ARC","FLAT"}:
        match=re.fullmatch(r"gemini:GEMINI/(S20241228S\d{4}\.fits)",item["uri"])
        if match:
            name=match[1]
            to_read[name]=(item["observationID"],item["type"])
if len(to_read)!=8:
    raise ValueError("Expected 4 nighttime arcs and 4 flats of this sequence")

science=[]
for name in ("S20241228S0088.fits","S20241228S0089.fits"):
    with fits.open(root/name,memmap=True) as hdus:
        h=hdus[0].header
        science.append({key:h[key] for key in ("CENTWAVE","MASKNAME","GRATING","INSTRUME","DATALAB","DETTYPE")})
def acquire(pair):
    name,(dataset,kind)=pair
    location=f"https://ws.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/data/pub/GEMINI/{name}"
    temporary=root/(name+"-incomplete")
    checksum=sha256()
    size=0
    with urllib.request.urlopen(location,timeout=40) as response, temporary.open("xb") as file:
        for part in iter(lambda:response.read(1024**2),b""):
            size+=len(part)
            if size>128*1024**2:
                raise ValueError(f"{name}: file exceeds bound")
            checksum.update(part)
            file.write(part)
    with fits.open(temporary,memmap=True) as hdus:
        hdus.verify("exception")
        h=hdus[0].header
        details={key:h[key] for key in ("CENTWAVE","MASKNAME","GRATING","INSTRUME","DATALAB","DETTYPE","OBSCLASS","OBSTYPE","UTSTART")}
        if details["DATALAB"]!=dataset or details["OBSTYPE"]!=kind or len(hdus)!=13:
            raise ValueError(f"{name}: calibration identity differs")
        matches=[row["DATALAB"] for row in science if all(details[key]==row[key] for key in (
            "CENTWAVE","MASKNAME","GRATING","INSTRUME","DETTYPE"
        ))]
        binnings={hdu.header["CCDSUM"] for hdu in hdus[1:]}
        if len(binnings)!=1 or not matches:
            raise ValueError(f"{name}: calibration configuration differs")
        lamp={k:h[k] for k in ("GCALLAMP","GCALSHUT","GCALFILT","GCALDIFF") if k in h}
    temporary.rename(root/name)
    return details|{"file":name,"fitsSha256":checksum.hexdigest(),"bytes":size,"url":location,
                    "matchesScienceDataset":matches,"detectorBinning":next(iter(binnings)),"lamp":lamp}
with ThreadPoolExecutor(max_workers=3) as pool:
    results=list(pool.map(acquire,sorted(to_read.items())))
with (root/"archi-flat-gemini.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(results,out,indent=2,sort_keys=True)
    out.write("\n")
for item in results:
    print(item["file"],item["OBSTYPE"],item["CENTWAVE"],item["UTSTART"],item["lamp"],item["matchesScienceDataset"],flush=True)