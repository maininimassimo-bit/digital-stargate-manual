"""Acquire full field narrow spectral controls and all associations needed for sky provenance."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode,urlsplit
from urllib.request import urlopen
from xml.etree import ElementTree as ET

work,=map(Path,sys.argv[1:])
products={
    "A785":"ADP.2016-07-14T14:17:17.785",
    "A818":"ADP.2016-07-14T14:17:17.818",
    "A826":"ADP.2016-07-14T14:17:17.826",
    "C450":"ADP.2016-07-15T13:22:09.450",
}

def read(url,max_bytes):
    with urlopen(url,timeout=40) as response:
        payload=response.read(max_bytes+1)
    if len(payload)>max_bytes:
        raise ValueError(f"Oversized response from {urlsplit(url).hostname}")
    return payload

def save(name,payload):
    with (work/name).open("xb") as target:
        target.write(payload)
    return dict(name=name,bytes=len(payload),sha256=sha256(payload).hexdigest())

def fetch(pair):
    label,id_=pair
    query=urlencode({"ID":"ivo://eso.org/ID?"+id_,"BAND":"6.551e-7 6.587e-7"})
    url="https://dataportal.eso.org/dataPortal/soda/sync?"+query
    cube=save(label+".fits",read(url,80_000_000))
    cube.update(label=label,archiveId=id_,url=url)
    return cube

def get_c_log():
    query=urlencode({"ID":"ivo://eso.org/ID?"+products["C450"]})
    data=read("https://archive.eso.org/datalink/links?"+query,200_000)
    table,=[n for n in ET.fromstring(data).findall(".//{*}RESOURCE/{*}TABLE")
            if n.find(".//{*}TABLEDATA") is not None]
    fields=[node.attrib["name"] for node in table.findall("{*}FIELD")]
    values=[dict(zip(fields,[(e.text or "").strip() for e in row],strict=True))
            for row in table.findall(".//{*}TABLEDATA/{*}TR")]
    item,=[r for r in values if r["semantics"]=="#auxiliary" and r["eso_category"]=="ANCILLARY.README"]
    if item["ID"]!="ivo://eso.org/ID?"+products["C450"] or urlsplit(item["access_url"]).hostname!="dataportal.eso.org":
        raise ValueError("Unexpected ancillary identity")
    datalink=save("C450-DataLink.xml",data)
    log=save("pipeline-C450.log",read(item["access_url"],3_000_000))
    log.update(url=item["access_url"],original=item["eso_origfile"],parentId=products["C450"])
    return dict(datalink=datalink,log=log)

with ThreadPoolExecutor(max_workers=5) as pool:
    c=pool.submit(get_c_log)
    cubes=list(pool.map(fetch,products.items()))
    ancillary=c.result()
with (work/"acquisizione.json").open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(dict(cubes=cubes,ancillary=ancillary),indent=2,sort_keys=True),file=f)
