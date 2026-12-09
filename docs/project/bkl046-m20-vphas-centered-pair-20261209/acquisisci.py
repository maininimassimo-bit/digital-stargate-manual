from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
import json
from pathlib import Path
import tempfile
from urllib.parse import urlencode
from urllib.request import urlopen
from xml.etree import ElementTree as ET

ROOT=Path(__file__).parent
API="https://archive.eso.org/datalink/links?"
EXPECTED_SODA="https://dataportal.eso.org/dataPortal/soda/sync"


def obtain(item):
    role,product=item
    if not product.startswith("ADP."):
        raise ValueError(product)
    pid="ivo://eso.org/ID?"+product
    metadata=API+urlencode({"ID":pid})
    with urlopen(metadata,timeout=30) as reply:
        raw=reply.read(1_000_001)
    assert len(raw)<1_000_001
    tree=ET.fromstring(raw)
    params=[p.attrib for p in tree.iter() if p.tag.split("}")[-1]=="PARAM"]
    assert any(p.get("name")=="accessURL" and p.get("value")==EXPECTED_SODA for p in params)
    assert any(p.get("name")=="ID" and p.get("value")==pid for p in params)
    with (ROOT/f"{role}-datalink.xml").open("xb") as file:
        file.write(raw)
    url=EXPECTED_SODA+"?"+urlencode({"ID":pid,"CIRCLE":"270.675 -22.9716666667 0.1771"})
    destination=ROOT/f"{role}.fits"
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        temporary=Path(folder)/"image"
        with urlopen(url,timeout=70) as reply,temporary.open("xb") as file:
            size=0
            for block in iter(lambda:reply.read(1<<20),b""):
                size+=len(block)
                if size>128*(1<<20):
                    raise ValueError("SODA response too large")
                file.write(block)
        with temporary.open("rb") as stream:
            assert stream.read(8)==b"SIMPLE  "
            stream.seek(0)
            pin=file_digest(stream,"sha256").hexdigest()
        temporary.rename(destination)
    return dict(product=product,role=role,file=destination.name,soda=url,datalink=metadata,bytes=size,sha256=pin)


if __name__=="__main__":
    with (ROOT/"geometria.json").open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()=="ce947709d2409955f59f6fac3ec24bd2a3226cf08001249c43730e4a0ca5cda5"
    geom=json.loads((ROOT/"geometria.json").read_bytes())
    pair=geom["pairs"][0]
    assert pair["commonCenter"] and pair["commonGrid"]==15790
    with ThreadPoolExecutor(max_workers=2) as pool:
        report=list(pool.map(obtain,((role,pair[role]) for role in ("ha","r"))))
    with (ROOT/"acquisizione.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,sort_keys=True)
        out.write("\n")
    print([(r["role"],r["bytes"],r["sha256"]) for r in report],flush=True)
