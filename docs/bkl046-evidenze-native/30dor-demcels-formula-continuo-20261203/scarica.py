from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs,urlsplit
from urllib.request import urlopen
import xml.etree.ElementTree as ET


def main():
    directory=Path(sys.argv[1])
    doc=ET.fromstring((directory/"inventario.xml").read_bytes())
    columns=[f.get("name") for f in doc.findall(".//{*}FIELD")]
    sources={}
    for row in doc.findall(".//{*}TR"):
        values=dict(zip(columns,[d.text or "" for d in row.findall("{*}TD")],strict=True))
        url=values["access_url"]
        parts=urlsplit(url)
        assert (parts.scheme,parts.netloc,parts.path)==("https","datalab.noirlab.edu","/svc/cutout")
        leaf=parse_qs(parts.query).get("siaRef",[])
        if len(leaf)==1:
            sources[leaf[0]]=url
    tags=[(tile,mode) for tile in ("LMC_c45_T09","LMC_c47_T08") for mode in ("N673.t060","N673.t400")]
    def fetch(args):
        tile,mode=args
        file=tile+"."+mode+".dr01.fits"
        url=sources[file]
        with urlopen(url,timeout=22) as reply:
            raw=reply.read(6*1024*1024+1)
        if not raw.startswith(b"SIMPLE  =") or len(raw)>6*1024*1024 or len(raw)%2880:
            raise ValueError(f"Incomplete FITS {file}")
        with (directory/file).open("xb") as out:
            out.write(raw)
        return dict(tile=tile,mode=mode,file=file,url=url,sha256=sha256(raw).hexdigest())
    with ThreadPoolExecutor(max_workers=4) as pool:
        report=list(pool.map(fetch,tags))
    with (directory/"sii-acquisizione.json").open("x", encoding="utf-8") as out:
        json.dump(report,out,indent=2)
        out.write("\n")
    print(len(report),"FITS")


if __name__=="__main__":
    main()
