from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
import json
from pathlib import Path
import tempfile
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen
from xml.etree import ElementTree as ET

ROOT=Path(__file__).parent
ORIGIN="https://dataportal.eso.org"
SODA=ORIGIN+"/dataPortal/soda/sync"


def acquire(item):
    role,url,pid,expected_size=item
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        scratch=Path(folder)/"product"
        count=0
        with urlopen(url,timeout=60) as reply,scratch.open("xb") as file:
            length=reply.headers.get("Content-Length")
            for block in iter(lambda:reply.read(4<<20),b""):
                count+=len(block)
                if count>800_000_000:
                    raise ValueError(f"{role}: unexpected size")
                file.write(block)
        if length is not None:
            assert count==int(length)
        if expected_size is not None:
            assert count==expected_size
        assert count%2880==0
        with scratch.open("rb") as stream:
            assert stream.read(8)==b"SIMPLE  "
            stream.seek(0)
            pin=file_digest(stream,"sha256").hexdigest()
        target=ROOT/(role+".fits")
        scratch.rename(target)
    return dict(role=role,pid=pid,url=url,file=target.name,bytes=count,sha256=pin)


if __name__=="__main__":
    with (ROOT/"selezione.json").open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()=="6ea3cccb5534e7e5e5926509c9d4625aaecd80525c13d9659b32fb3b27f2eec6"
    selected=json.loads((ROOT/"selezione.json").read_bytes())["selected"]
    assert selected.startswith("ADP.")
    dataset="ivo://eso.org/ID?"+selected
    link="https://archive.eso.org/datalink/links?"+urlencode({"ID":dataset})
    with urlopen(link,timeout=30) as reply:
        raw=reply.read(1_000_001)
    assert len(raw)<1_000_001
    tree=ET.fromstring(raw)
    params=[p.attrib for p in tree.iter() if p.tag.split("}")[-1]=="PARAM"]
    assert any(p.get("name")=="accessURL" and p.get("value")==SODA for p in params)
    assert any(p.get("name")=="ID" and p.get("value")==dataset for p in params)
    candidates=[]
    for node in tree.iter():
        if node.tag.split("}")[-1]=="TR":
            cells=[child.text for child in node]
            if "ANCILLARY.WEIGHTMAP" in cells and "#auxiliary" in cells:
                candidates.append(cells)
    assert len(candidates)==1 and candidates[0][0]==dataset
    weight_url=candidates[0][1]
    weight=urlsplit(weight_url)
    assert weight.scheme=="https" and weight.netloc=="dataportal.eso.org" and weight.path.startswith("/dataPortal/file/ADP.")
    with (ROOT/"i-datalink.xml").open("xb") as file:
        file.write(raw)
    items=(
        ("iScience",ORIGIN+"/dataPortal/file/"+selected,selected,None),
        ("iWeight",weight_url,weight.path.rsplit("/",1)[1],int(candidates[0][7])),
        ("iCut",SODA+"?"+urlencode({"ID":dataset,"CIRCLE":"270.675 -22.9716666667 0.1771"}),selected,None),
    )
    with ThreadPoolExecutor(max_workers=3) as pool:
        results=list(pool.map(acquire,items))
    with (ROOT/"acquisizione.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(results,out,indent=2,sort_keys=True)
        out.write("\n")
    print([(row["role"],row["bytes"]) for row in results],flush=True)
