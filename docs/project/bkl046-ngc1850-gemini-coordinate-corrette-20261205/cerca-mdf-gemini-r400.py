"""Resolve a public Gemini MOS mask definition by its exact FITS mask name."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request
from urllib.error import HTTPError

root,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits

gem="https://archive.gemini.edu"
cadc="https://ws.cadc-ccda.hia-iha.nrc-cnrc.gc.ca"
can="https://ws-cadc.canfar.net/minoc/files"
name="GS2012BQ049-46"
queries={
    "gemini-mdf":f"{gem}/file/{name}.fits",
    "gemini-file-control":f"{gem}/file/S20121209S0054.fits",
    "cadc-mdf":f"{cadc}/data/pub/GEMINI/{name}.fits",
    "cadc-file-control":f"{cadc}/data/pub/GEMINI/S20121209S0054.fits",
    "canfar-mdf":f"{can}/gemini:GEMINI/{name}.fits",
    "cadc-links":f"{cadc}/caom2ops/datalink?"+urllib.parse.urlencode({"ID":"gemini:GEMINI/S20121209S0054.fits"}),
    "gemini-mask-summary":f"{gem}/jsonsummary/progid=GS-2012B-Q-49/focal_plane_mask={name}",
    "gemini-program":f"{gem}/programinfo/GS-2012B-Q-49",
}
def fetch(item):
    key,url=item
    row={"url":url}
    try:
        try:
            request=urllib.request.Request(url,headers={"User-Agent":"DigitalStarGate-archive-audit/1.0"})
            response=urllib.request.urlopen(request,timeout=22)
        except HTTPError as err:
            response=err
        with response as f:
            blob=f.read(800_001)
            row.update(status=f.status,mediaType=f.headers.get_content_type(),effectiveUrl=f.geturl(),
                       readBytes=len(blob),truncated=len(blob)>800_000,
                       inspectedSha256=hashlib.sha256(blob).hexdigest(),
                       httpLength=f.headers.get("Content-Length"))
        if row["status"]==200 and blob.startswith(b"SIMPLE  =") and len(blob)<=800_000:
            with fits.open(BytesIO(blob),memmap=False) as ff:
                tables=[{"name":x.name,"columns":x.columns.names,"rows":len(x.data)} for x in ff if isinstance(x,fits.BinTableHDU)]
                row["fitsTables"]=tables
                row["possibleMdf"]=any(any("SLIT" in n.upper() for n in tab["columns"]) for tab in tables)
        if not row["truncated"]:
            dest=root/f"gs2012-mask-{key}.response"
            with dest.open("xb") as file:
                file.write(blob)
    except (OSError,ValueError) as error:
        row["error"]=str(error)
    return key,row
with ThreadPoolExecutor(max_workers=4) as pool:
    records=dict(pool.map(fetch,queries.items()))
with (root/"gs2012-mdf-accessi.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump(records,f,indent=2,sort_keys=True)
    f.write("\n")
print(json.dumps({key:[r.get("status"),r.get("readBytes"),r.get("possibleMdf"),r.get("error")] for key,r in records.items()}))
