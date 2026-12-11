"""Acquire Gaia DR3 sources around the exact paired-field footprints."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree

SOURCE = "5d2ab10382bcb767137824f4cca33c0f5c0e454ccb9ea9d9aae7571827e6df7f"
TARGET = "45354b36f6dd99c50055d55405f54b29dfb3dc43dd382d382673088f97122fcf"
SERVICES = ("https://gaia.aip.de/tap/sync",)
FIELDS = ("source_id","ra","dec","pmra","pmdec","ref_epoch","phot_g_mean_mag")


def pin(raw):
    return sha256(raw).hexdigest()


def load(path, expected):
    raw = path.read_bytes()
    if pin(raw) != expected:
        raise ValueError(f"Unexpected input: {path.name}")
    return json.loads(raw)


def save(path, raw):
    if path.exists():
        assert path.read_bytes() == raw
        return
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes() == raw


def fetch(root, name, field):
    corners = [(min(t["sky"][i] for t in field["tiles"]),max(t["sky"][i] for t in field["tiles"]))
               for i in (0,1)]
    (a,b), (c,d) = corners
    if not (0.25 < a <= b < 359.75 and -89.9 < c <= d < 89.9):
        raise ValueError("Footprint not supported by fixed rectangular query")
    query = ("SELECT TOP 20000 " + ",".join(FIELDS) + "\nFROM gaiadr3.gaia_source\n"
             f"WHERE ra BETWEEN {a-.25:.9f} AND {b+.25:.9f}\n"
             f"AND dec BETWEEN {c-.10:.9f} AND {d+.10:.9f}\n"
             "AND phot_g_mean_mag < 15.5\nORDER BY source_id\n").encode()
    save(root / (name + ".adql"), query)
    body = urlencode({"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"csv","QUERY":query.decode()}).encode()
    failures = []
    for service, method in [(SERVICES[0],"savedOrGet"),(SERVICES[0],"post"),(SERVICES[0],"get")]:
        try:
            captured = root / (name + ".vot")
            if method=="savedOrGet" and captured.is_file():
                raw = captured.read_bytes()
            else:
                request = Request(service,data=body) if method=="post" else Request(service+"?"+body.decode())
                with urlopen(request,timeout=35) as remote:
                    if urlsplit(remote.geturl()).hostname != urlsplit(service).hostname:
                        raise ValueError("Unexpected TAP host")
                    raw = remote.read(8_000_001)
            if not 0 < len(raw) <= 8_000_000:
                raise ValueError("Unexpected catalogue size")
            xml = ElementTree.fromstring(raw)
            status = [p.get("value") for p in xml.findall(".//{*}INFO") if p.get("name")=="QUERY_STATUS"]
            queries = [p.get("value") for p in xml.findall(".//{*}INFO") if p.get("name")=="QUERY"]
            if len(queries)!=1 or queries[0].strip()!=query.decode().strip():
                raise ValueError("Gaia TAP returned a different query")
            table, = xml.findall(".//{*}TABLE")
            columns = tuple(p.get("name") for p in table.findall("{*}FIELD"))
            cells = [[td.text or "" for td in tr.findall("{*}TD")]
                     for tr in table.findall(".//{*}TR")]
            if status != ["OK"] or columns != FIELDS or not 0 < len(cells) < 20000:
                raise ValueError("Unexpected Gaia TAP result or truncation")
            rows = [dict(zip(FIELDS,line,strict=True)) for line in cells]
            encoded = io.StringIO(newline="")
            writer = csv.DictWriter(encoded,FIELDS)
            writer.writeheader()
            writer.writerows(rows)
            catalogue = encoded.getvalue().encode()
            ids = [int(row["source_id"]) for row in rows]
            if ids != sorted(set(ids)) or any(not float(row["phot_g_mean_mag"]) < 15.5 for row in rows):
                raise ValueError("Unexpected Gaia row selection")
        except (OSError, ValueError, ElementTree.ParseError) as error:
            failures.append(f"{service}: {error}")
            continue
        save(root / (name + ".vot"), raw)
        save(root / (name + ".csv"), catalogue)
        return {"field":name,"sha256":pin(catalogue),"votableSha256":pin(raw),"querySha256":pin(query),"rows":len(rows),"service":service,
                "bytes":len(raw)}
    raise RuntimeError("; ".join(failures))


def main(root, target):
    files = load(target,TARGET)["fieldMeasurements"]
    with ThreadPoolExecutor(max_workers=3) as workers:
        futures = [workers.submit(fetch, root, key, field) for key, field in sorted(files.items())]
        records = [future.result() for future in futures]
    raw = (json.dumps(records, sort_keys=True, indent=2)+"\n").encode()
    save(root/"cataloghi.json", raw)
    print(pin(raw), [(r["field"],r["rows"]) for r in records])


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
