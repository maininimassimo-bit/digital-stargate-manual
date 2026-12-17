"""Verify the three TAP subdivisions independently from their saved artifacts."""
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

PATTERN=re.compile(r"ra BETWEEN ([0-9.]+) AND ([0-9.]+)\nAND dec BETWEEN ([0-9.]+) AND ([0-9.]+)")


def read(path,expected):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==expected
    return raw


def ranges(query):
    match=PATTERN.search(query)
    bounds=tuple(map(Decimal,match.groups()))
    return bounds,PATTERN.sub("<coordinates>",query)


def main(root):
    records=json.loads((root/"cataloghi.json").read_bytes())
    audited=[]
    for item in records:
        parts=item.get("partitionedRectangles")
        if not parts:
            continue
        name=item["field"]
        whole=read(root/(name+".adql"),item["querySha256"]).decode()
        (a,b,c,d),standard=ranges(whole)
        cell_set=set()
        sources={}
        for part in parts:
            sub=read(root/part["adql"],part["querySha256"]).decode()
            (lo,hi,lower,upper),shape=ranges(sub)
            assert standard==shape and a<=lo<hi<=b and c<=lower<upper<=d
            cell=(lo,hi,lower,upper)
            assert cell not in cell_set
            cell_set.add(cell)
            xml=ET.fromstring(read(root/part["votable"],part["votableSha256"]))
            table,=xml.findall(".//{*}TABLE")
            rows=[[td.text or "" for td in tr.findall("{*}TD")] for tr in table.findall(".//{*}TR")]
            assert len(rows)==part["rows"]
            assert all(lo<=Decimal(row[1])<=hi and lower<=Decimal(row[2])<=upper and Decimal(row[-1])<Decimal("15.5")
                       for row in rows)
            for row in rows:
                assert sources.setdefault(int(row[0]),row)==row
        xs=sorted({x for cell in cell_set for x in cell[:2]})
        ys=sorted({y for cell in cell_set for y in cell[2:]})
        assert [xs[0],xs[-1],ys[0],ys[-1]]==[a,b,c,d]
        expected={(lo,hi,lower,upper) for lo,hi in zip(xs,xs[1:]) for lower,upper in zip(ys,ys[1:])}
        assert cell_set==expected
        catalogue=list(csv.reader(io.StringIO(read(root/(name+".csv"),item["sha256"]).decode())))
        assert catalogue[1:]==[sources[key] for key in sorted(sources)]
        assert len(sources)==item["rows"]
        audited.append(dict(field=name,subqueries=len(parts),rows=len(sources),exactUnionVerified=True))
    assert sorted(row["field"] for row in audited)==["5080","5124","5126"]
    result=dict(rectangles=audited,usesExistingResponsesOnly=True)
    with (root/"verifica-gaia.json").open("x",encoding="ascii") as output:
        json.dump(result,output,sort_keys=True,indent=2)
    print(json.dumps(result))


if __name__=="__main__":
    main(Path(sys.argv[1]))
