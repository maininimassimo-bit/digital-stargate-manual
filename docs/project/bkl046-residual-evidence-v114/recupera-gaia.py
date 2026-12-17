"""Recover Gaia timeout rectangles by bounded subdivision and exact union."""
from concurrent.futures import ThreadPoolExecutor
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlencode,urlsplit
from urllib.request import urlopen
from xml.etree import ElementTree as ET

NAMES=("5080","5124","5126")
RANGES=re.compile(r"ra BETWEEN ([0-9.]+) AND ([0-9.]+)\nAND dec BETWEEN ([0-9.]+) AND ([0-9.]+)")
SERVICE="https://gaia.aip.de/tap/sync"


def pin(raw):
    return sha256(raw).hexdigest()


def save(path,raw):
    if not path.exists():
        with path.open("xb") as out:
            out.write(raw)
    assert path.read_bytes()==raw


def split(a,b,step):
    at=a
    while at<b:
        end=min(at+step,b)
        yield f"{at:.9f}",f"{end:.9f}"
        at=end


def fetch(item):
    name,query,folder,fields=item
    xml_file=folder/(name+".vot")
    if xml_file.exists():
        raw=xml_file.read_bytes()
    else:
        params=urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="votable",QUERY=query))
        with urlopen(SERVICE+"?"+params,timeout=25) as response:
            assert urlsplit(response.geturl()).hostname=="gaia.aip.de"
            raw=response.read(8_000_001)
    assert 0<len(raw)<=8_000_000
    xml=ET.fromstring(raw)
    status=[p.get("value") for p in xml.findall(".//{*}INFO") if p.get("name")=="QUERY_STATUS"]
    source=[p.get("value") for p in xml.findall(".//{*}INFO") if p.get("name")=="QUERY"]
    assert status==["OK"] and len(source)==1 and source[0].strip()==query.strip(),name
    table,=xml.findall(".//{*}TABLE")
    assert tuple(p.get("name") for p in table.findall("{*}FIELD"))==fields
    rows=[tuple(cell.text or "" for cell in tr.findall("{*}TD")) for tr in table.findall(".//{*}TR")]
    assert len(rows)<20000 and all(len(row)==len(fields) and float(row[-1])<15.5 for row in rows)
    qfile=folder/(name+".adql")
    save(qfile,query.encode())
    save(xml_file,raw)
    return dict(adql=qfile.name,querySha256=pin(query.encode()),votable=xml_file.name,
                votableSha256=pin(raw),rows=len(rows)),rows


def recover(root,name,fields):
    query=(root/(name+".adql")).read_text(encoding="ascii")
    match=RANGES.search(query)
    assert match
    a,b,c,d=map(Decimal,match.groups())
    items=[]
    for i,(lo,hi) in enumerate(split(a,b,Decimal(".24"))):
        for j,(bottom,top) in enumerate(split(c,d,Decimal(".19"))):
            clause=f"ra BETWEEN {lo} AND {hi}\nAND dec BETWEEN {bottom} AND {top}"
            items.append((f"{name}-part-{i}-{j}",query.replace(match[0],clause),root,fields))
    unique={}
    receipt=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for record,rows in pool.map(fetch,items):
            receipt.append(record)
            for row in rows:
                key=int(row[0])
                assert unique.setdefault(key,row)==row
    assert 0<len(unique)<20000
    output=io.StringIO(newline="")
    writer=csv.writer(output)
    writer.writerow(fields)
    for key in sorted(unique):
        writer.writerow(unique[key])
    raw=output.getvalue().encode()
    save(root/(name+".csv"),raw)
    return dict(field=name,sha256=pin(raw),querySha256=pin((root/(name+".adql")).read_bytes()),
                rows=len(unique),service=SERVICE,partitionedRectangles=receipt)


def main(root,original):
    helper=original.read_bytes()
    assert pin(helper)=="cd0f34c9642d2993bcf968e47781d12029ba9427c25c29b47e634620c55d93e6"
    env={"__name__":"original"}
    exec(compile(helper,str(original),"exec"),env)
    raw=(root/"finestre.json").read_bytes()
    assert pin(raw)=="3bd033c7a46feb1d9ff0c4f01bddb3218a17ba7eae40c10a5c2f1e9287e61b4e"
    report=[]
    for name,field in sorted(json.loads(raw)["fieldMeasurements"].items()):
        if not field["tiles"]:
            result=dict(field=name,rows=0,reason="NO_BACKGROUND_WINDOWS")
        elif name in NAMES:
            result=recover(root,name,env["FIELDS"])
        else:
            assert (root/(name+".vot")).is_file()
            result=env["fetch"](root,name,field)
        report.append(result)
        print(name,result["rows"],flush=True)
    assert len(report)==22
    payload=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
    save(root/"cataloghi.json",payload)
    print(pin(payload))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
