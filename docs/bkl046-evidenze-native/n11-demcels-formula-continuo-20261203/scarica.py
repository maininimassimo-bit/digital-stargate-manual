from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs,urlsplit
from urllib.request import urlopen
import xml.etree.ElementTree as ET


def main():
    directory,source=map(Path,sys.argv[1:])
    original=(source/"acquisizione.json").read_bytes()
    if sha256(original).hexdigest()!="3961adb4f36fed41bcee6328b2e2eaafa1c44d5ba02f460bad2393cef19c0531":
        raise ValueError("Earlier collection changed")
    fields=sorted({(r["field"],r["tile"]) for r in json.loads(original)})
    work=[]
    for field,tile in fields:
        doc=ET.fromstring((source/(field+"-listing.xml")).read_bytes())
        columns=[v.get("name") for v in doc.findall(".//{*}FIELD")]
        for exposure in ("N673.t060","N673.t800"):
            wanted=tile+"."+exposure+".dr01.fits"
            candidates=set()
            for row in doc.findall(".//{*}TR"):
                parsed=dict(zip(columns,[d.text or "" for d in row.findall("{*}TD")],strict=True))
                url=parsed["access_url"]
                link=urlsplit(url)
                if (link.scheme,link.netloc,link.path)!=("https","datalab.noirlab.edu","/svc/cutout"):
                    raise ValueError("Unexpected cutout service")
                if parse_qs(link.query).get("siaRef")==[wanted]:
                    candidates.add(url)
            url,=candidates
            work.append((field,tile,exposure,url))
    def fetch(args):
        field,tile,exposure,url=args
        with urlopen(url,timeout=22) as response:
            raw=response.read(4*1024*1024+1)
        if not raw.startswith(b"SIMPLE  =") or len(raw)>4*1024*1024 or len(raw)%2880:
            raise ValueError("Incomplete FITS")
        filename=f"{field}-{tile}-{exposure}.fits"
        with (directory/filename).open("xb") as out:
            out.write(raw)
        return dict(field=field,tile=tile,exposure=exposure,url=url,file=filename,sha256=sha256(raw).hexdigest())
    with ThreadPoolExecutor(max_workers=6) as pool:
        report=list(pool.map(fetch,work))
    with (directory/"sii-acquisizione.json").open("x", encoding="utf-8") as out:
        json.dump(report,out,indent=2)
        out.write("\n")
    print(len(report),"FITS")


if __name__=="__main__":
    main()
