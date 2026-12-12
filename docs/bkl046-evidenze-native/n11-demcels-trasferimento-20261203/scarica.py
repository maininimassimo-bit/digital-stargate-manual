from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs,urlsplit
from urllib.request import urlopen
import xml.etree.ElementTree as ET


def main():
    directory=Path(sys.argv[1])
    plan=json.loads((directory/"protocollo.json").read_bytes())
    allowed=("N662.t030","r.t008","r.t060","ha_sub_r")
    jobs=[]
    for field in plan["centers"]:
        doc=ET.fromstring((directory/(field+"-listing.xml")).read_bytes())
        statuses=[x.get("value") for x in doc.findall(".//{*}INFO") if x.get("name")=="QUERY_STATUS"]
        if statuses!=["OK"]:
            raise ValueError(f"Non-complete SIA inventory {field}")
        labels=[x.get("name") for x in doc.findall(".//{*}FIELD")]
        entries={}
        for row in doc.findall(".//{*}TR"):
            values=dict(zip(labels,[v.text or "" for v in row.findall("{*}TD")],strict=True))
            url=values["access_url"]
            parsed=urlsplit(url)
            if parsed.scheme!="https" or parsed.netloc!="datalab.noirlab.edu" or parsed.path!="/svc/cutout":
                raise ValueError("Unexpected Data Lab endpoint")
            files=parse_qs(parsed.query).get("siaRef",[])
            if len(files)!=1:
                continue
            match=re.fullmatch(r"(LMC_c\d+_T\d+)\.(N662\.t030|r\.t008|r\.t060|ha_sub_r)\.dr01\.fits",files[0])
            if match:
                tile,kind=match.groups()
                entries.setdefault(tile,{})[kind]=url
        for tile,modes in sorted(entries.items()):
            if all(p in modes for p in allowed):
                jobs.extend((field,tile,kind,modes[kind]) for kind in allowed)
    if not 4<=len(jobs)<=64:
        raise ValueError("Unexpected size for external field inventory")
    def fetch(job):
        field,tile,kind,url=job
        with urlopen(url,timeout=22) as reply:
            raw=reply.read(4*1024*1024+1)
        if not raw.startswith(b"SIMPLE  =") or len(raw)>4*1024*1024 or len(raw)%2880:
            raise ValueError("Incomplete DeMCELS FITS")
        filename=f"{field}-{tile}-{kind}.fits"
        with (directory/filename).open("xb") as out:
            out.write(raw)
        return dict(field=field,tile=tile,kind=kind,url=url,filename=filename,bytes=len(raw),sha256=sha256(raw).hexdigest())
    with ThreadPoolExecutor(max_workers=6) as pool:
        report=list(pool.map(fetch,jobs))
    (directory/"acquisizione.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(len(report),sorted({(r["field"],r["tile"]) for r in report}))


if __name__=="__main__":
    main()
