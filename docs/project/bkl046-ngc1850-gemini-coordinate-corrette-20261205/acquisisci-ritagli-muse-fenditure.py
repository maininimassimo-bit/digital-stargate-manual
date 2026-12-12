"""Acquire bounded public ESO MUSE cutouts for projecting the GMOS slit."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

root,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits

products=[
    ("2019","ADP.2019-02-12T00:08:39.797","77.1668592099 -68.7647693739 0.003"),
    ("2020","ADP.2021-01-13T08:48:35.461","77.1682939766 -68.7653835728 0.003"),
    ("2021","ADP.2021-02-13T07:56:11.639","77.1695007081 -68.7651776140 0.003"),
]
def read(url,maxbytes):
    with urllib.request.urlopen(url,timeout=45) as r:
        data=r.read(maxbytes+1)
    if len(data)>maxbytes:
        raise ValueError(f"Transfer exceeded the cap: {url}")
    return data

def fetch(item):
    date,identifier,position=item
    id="ivo://eso.org/ID?"+identifier
    url="https://archive.eso.org/datalink/links?"+urllib.parse.urlencode({"ID":id})
    descriptor=read(url,256*1024)
    links=ET.fromstring(descriptor)
    services=[]
    for group in links.findall(".//{*}RESOURCE"):
        parameters={v.get("name"):v.get("value") for v in group.findall("{*}PARAM")}
        if "soda" in str(parameters.get("standardID","")).lower() and "sync" in parameters["standardID"].lower():
            services.append(parameters["accessURL"])
    services=sorted(set(services))
    if len(services)!=1 or urllib.parse.urlsplit(services[0]).hostname!="dataportal.eso.org":
        raise ValueError(f"Unexpected SODA access URL: {services}")
    cutout_url=services[0]+"?"+urllib.parse.urlencode({"ID":id,"CIRCLE":position,"BAND":"6.504e-7 6.611e-7"})
    cutout=root/f"muse-fenditura-{date}.fits"
    if cutout.exists():
        blob=cutout.read_bytes()
    else:
        blob=read(cutout_url,24*1024**2)
    if not blob.startswith(b"SIMPLE  =") or len(blob)%2880:
        raise ValueError(f"Non-FITS ESO cutout: {blob[:100]}")
    with fits.open(BytesIO(blob),memmap=False) as ff:
        if ff[0].header["SPECSYS"]!="BARYCENT" or ff["DATA"].header["CTYPE3"]!="AWAV":
            raise ValueError("Unexpected MUSE spectral frame")
        if ff["DATA"].shape!=ff["STAT"].shape:
            raise ValueError("Science/variance shape differs")
        h=ff["DATA"].header
        low=h["CRVAL3"]+(1-h["CRPIX3"])*h["CD3_3"]
        high=low+(h["NAXIS3"]-1)*h["CD3_3"]
        if not (6501<=low<=6510 and 6604<=high<=6614):
            raise ValueError(f"Unbounded band in cutout: {low}, {high}")
        if not cutout.exists():
            with cutout.open("xb") as f:
                f.write(blob)
        desc=root/f"muse-fenditura-{date}-datalink.xml"
        if not desc.exists():
            with desc.open("xb") as f:
                f.write(descriptor)
        return {"epoch":date,"product":id,"url":cutout_url,"datalink":url,
                "datalinkSha256":hashlib.sha256(descriptor).hexdigest(),
                "file":cutout.name,"sha256":hashlib.sha256(blob).hexdigest(),
                "bytes":len(blob),"shape":list(ff["DATA"].shape),"airBandAngstrom":[low,high]}
with ThreadPoolExecutor(max_workers=3) as pool:
    results=list(pool.map(fetch,products))
with (root/"muse-ritagli-fenditure.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump(results,f,indent=2,sort_keys=True)
    f.write("\n")
print(json.dumps(results))
