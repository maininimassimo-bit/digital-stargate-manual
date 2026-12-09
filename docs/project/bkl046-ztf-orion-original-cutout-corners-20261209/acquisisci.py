"""Fetch the complete public PS1 mean catalog of the frozen Orion area."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from urllib.parse import urlencode,urlparse
from urllib.request import Request,urlopen


AUTHORITY = "c110244032d85516530986e11fc1799848bb72babe8e82423448761ecede4630"
ENDPOINT = "https://catalogs.mast.stsci.edu/api/v0.1/panstarrs/dr2/mean"


def csv_index(raw, columns):
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    rows = list(reader)
    ids = {row["objID"]: row for row in rows}
    if not rows or reader.fieldnames != columns or len(rows) != len(ids) or not all(i.isdigit() for i in ids):
        raise ValueError("Invalid catalog response")
    return ids


def fetch(url, maximum):
    with urlopen(Request(url),timeout=30) as reply:
        if reply.status != 200 or urlparse(reply.geturl()).hostname!="catalogs.mast.stsci.edu":
            raise ValueError("Unexpected MAST response")
        raw = reply.read(maximum+1)
    if len(raw)>maximum:
        raise ValueError("Catalog response exceeds storage bound")
    return raw


def main(root, old):
    protocol = (root/"protocollo.json").read_bytes()
    if sha256(protocol).hexdigest()!=AUTHORITY:
        raise ValueError("Frozen search plan differs")
    plan = json.loads(protocol)
    params = dict(ra=plan["raDeg"],dec=plan["decDeg"],radius=plan["coneRadiusDeg"],**plan["filters"])
    csv_url = ENDPOINT+".csv?"+urlencode(dict(params,pagesize=plan["pageSize"],columns="["+",".join(plan["columns"])+"]"))
    count_url = ENDPOINT+"/count.json?"+urlencode(params)
    raw = fetch(csv_url,8*1024*1024)
    count = json.loads(fetch(count_url,65536))
    indices = csv_index(raw,plan["columns"])
    query_count = count["data"][0][0] if isinstance(count,dict) and count.get("info")==[dict(name="count",type="INTEGER")] else count
    if isinstance(query_count,list) and len(query_count)==1 and isinstance(query_count[0],dict):
        query_count = query_count[0].get("count")
    if len(indices)!=query_count or not 1<=len(indices)<plan["pageSize"]:
        raise ValueError(f"Partial catalog reply: rows={len(indices)}, count={count!r}")
    subset = csv_index(old.read_bytes(),plan["columns"])
    exact = sum(indices.get(key)==value for key,value in subset.items())
    if exact!=len(subset) or len(subset)!=6509:
        raise ValueError("Earlier nested cone did not reproduce")
    with (root/"ps1-quadrante.csv").open("xb") as file:
        file.write(raw)
    result = dict(schema="BKL046_ORION_PS1_CORNERS_CATALOG_RECEIPT_V1", protocolSha256=AUTHORITY,
                  catalogUrl=csv_url,countUrl=count_url,countResponse=count,rows=len(indices),bytes=len(raw),
                  catalogSha256=sha256(raw).hexdigest(),priorRows=len(subset),exactPriorRows=exact)
    with (root/"acquisizione.json").open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2)
        writer.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
