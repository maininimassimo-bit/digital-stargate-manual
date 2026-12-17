"""Acquire header-only public GMOS examples from each relevant observation."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

root=Path(sys.argv[1])
sys.path.insert(0,sys.argv[2])
from astropy.io.fits import Header
candidates={}
for suffix in ("object-fits",):
    blob=(root/f"gmoss-standards-{suffix}.vot").read_bytes()
    for row in ET.fromstring(blob).findall(".//{*}TR"):
        key,kind,intent,uri,mjd=[td.text for td in row]
        leaf=uri.rsplit("/",1)[1]
        if not key.startswith("GS-CAL") and kind=="OBJECT" and intent=="calibration" and re.fullmatch(r"S\d{8}S\d{4}\.fits",leaf):
            candidates[leaf[:-5]]=(key,abs(float(mjd)-60672.097))
chosen=[(key,leaf) for leaf,(key,_) in sorted(candidates.items(),key=lambda i:i[1][1])]
def fetch(pair):
    identifier,leaf=pair
    location=f"https://ws.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/data/pub/GEMINI/{leaf}.fits?META=true"
    result={"observation":identifier,"url":location}
    try:
        try:
            request=urllib.request.Request(location,headers={"User-Agent":"DSG-research/1.0"})
            response=urllib.request.urlopen(request,timeout=22)
        except urllib.error.HTTPError as error:
            response=error
        with response as opened:
            blob=opened.read(768*1024+1)
            if len(blob)>768*1024:
                raise ValueError("Response exceeds the header-only cap")
            result.update(status=opened.status,mediaType=opened.headers.get_content_type(),
                          bytes=len(blob),sha256=sha256(blob).hexdigest())
        (root/(leaf+".header-standard-class")).write_bytes(blob)
        if result["status"]==200 and blob.startswith(b"SIMPLE  ="):
            cards=blob.decode("ascii").splitlines()
            stop=next(i for i,card in enumerate(cards) if card[:8].strip()=="END")
            header=Header.fromstring("\n".join(cards[:stop+1]),sep="\n")
            result["primary"]={key:header.get(key) for key in (
                "OBJECT","OBSTYPE","OBSCLASS","INSTRUME","MASKNAME","MASKTYP","GRATING","GRWLEN","CENTWAVE",
                "FILTER1","FILTER2","PA","IPA","RA","DEC","TELRA","TELDEC","GEMPRGID","DATALAB","DETTYPE",
            )}
    except (OSError,ValueError,TypeError) as error:
        result["error"]=str(error)
    return leaf,result

with ThreadPoolExecutor(max_workers=3) as pool:
    records=dict(pool.map(fetch,chosen))
with (root/"gemini-intestazioni-standard-classe.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(records,out,sort_keys=True,indent=2)
    out.write("\n")
for name,result in records.items():
    header=result.get("primary",{})
    print(name,result.get("status",result.get("error")),*[header.get(k) for k in ("OBJECT","OBSTYPE","MASKNAME","GRATING","CENTWAVE","PA")],flush=True)

