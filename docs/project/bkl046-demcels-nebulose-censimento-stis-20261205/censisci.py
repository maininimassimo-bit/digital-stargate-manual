"""Join STIS G750M and DeMCELS DR1 listings for the LMC PN survey."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen
import xml.etree.ElementTree as ET


PINS = {
    "lmc_class.html": "4bd7a6dd5e8f19d45f77c6b7c443a18f93c602f5525c1ea188d3b49a1a61bf94",
    "obs_8271.html": "9723aae455872f084dcac43b492ece150eae2c56859e9007b94df744fd4fbcB0".lower(),
}
PRODUCT = re.compile(r"(LMC_c\d+_T\d+)\.(ha_sub_r|N662\.t\d+)\.dr01\.fits")
COORDINATE = re.compile(r"[+-]?\d{1,2}:\d\d:\d\d(?:\.\d+)?")


class TableRows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.row = self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        if tag == "td" and self.row is not None:
            self.cell = []

    def handle_endtag(self, tag):
        if tag == "td" and self.row is not None and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        if tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = self.cell = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def rows(root, name):
    raw = (root/name).read_bytes()
    assert sha256(raw).hexdigest()==PINS[name]
    table = TableRows()
    table.feed(raw.decode("latin1"))
    return table.rows


def degrees(value, ra):
    a,b,c = map(float,value.strip("+-").split(":"))
    return (a+b/60+c/3600)*(15 if ra else (-1 if value.startswith("-") else 1))


def target_rows(root):
    positions = {}
    for cells in rows(root,"lmc_class.html"):
        if (len(cells)>3 and cells[0].startswith("LMC-") and all(COORDINATE.fullmatch(v) for v in cells[1:3])):
            positions[cells[0]]=cells[1:3]
    population = {}
    for cells in rows(root,"obs_8271.html"):
        if len(cells)>6 and cells[4]=="STIS/CCD" and cells[5] in ("G750M","MIRVIS"):
            target = cells[1]
            obs = {"id":cells[3].lower(),"seconds":int(cells[2]),"element":cells[5],"note":cells[7]}
            assert re.fullmatch(r"[a-z0-9]{9}",obs["id"])
            population.setdefault(target,[]).append(obs)
    return positions,{k:v for k,v in population.items() if any(o["element"]=="G750M" for o in v)}


def download(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=16) as response:
                assert urlsplit(response.geturl()).hostname == "datalab.noirlab.edu"
                raw = response.read(2*1024**2+1)
                assert 0 < len(raw) <= 2*1024**2
                return raw
        except (OSError,ValueError):
            if attempt==2:
                raise
            time.sleep(attempt+1)


def inspect(root, item, acquire):
    target, position, obs = item
    if position is None:
        return dict(target=target,positionJ2000=None,status="NO_CLASSIFICATION_COORDINATE",observations=obs)
    ra,dec = (degrees(v,k==0) for k,v in enumerate(position))
    url="https://datalab.noirlab.edu/sia/demcels_dr1?"+urlencode(
        dict(POS=f"{ra:.9f},{dec:.9f}",SIZE="0.017,0.017",FORMAT="image/fits"),safe=",/")
    path=root/(target+".xml")
    if acquire and not path.exists():
        raw=download(url)
        ET.fromstring(raw)
        with path.open("xb") as file:
            file.write(raw)
    raw=path.read_bytes()
    tree=ET.fromstring(raw)
    flags=[tag.get("value") for tag in tree.findall(".//{*}INFO")
           if "QUERY_STATUS" in (tag.get("name") or "")]
    assert not set(flags)&{"ERROR","OVERFLOW"}
    fields=[f.attrib["name"] for f in tree.findall(".//{*}FIELD")]
    candidates={}
    rows=tree.findall(".//{*}TR")
    for tr in rows:
        rec=dict(zip(fields,[(e.text or "").strip() for e in tr.findall("{*}TD")],strict=True))
        ref,=parse_qs(urlsplit(rec["access_url"]).query)["siaRef"]
        decoded=PRODUCT.fullmatch(ref)
        if decoded:
            tile,kind=decoded.groups()
            candidates.setdefault(tile,{})[kind]=ref
    matched={key:values for key,values in candidates.items() if "ha_sub_r" in values
             and any(v.startswith("N662") for v in values)}
    return dict(target=target,positionJ2000=position,status="QUERIED",observations=obs,
                query=url,responseSha256=sha256(raw).hexdigest(),siaRows=len(rows),sameTileMatchedCandidates=matched)


def main(root, output, mode):
    assert mode in ("acquire","replay")
    positions, population=target_rows(root)
    targets=[(t,positions.get(t),obs) for t,obs in sorted(population.items())]
    with ThreadPoolExecutor(max_workers=4 if mode=="acquire" else 1) as pool:
        report=list(pool.map(lambda item: inspect(root,item,mode=="acquire"),targets))
    assert next(row for row in report if row["target"]=="LMC-SMP-27")["sameTileMatchedCandidates"]
    out=dict(schema="BKL046_DEMCELS_STIS_PN_G750M_CENSUS_V1",hstCataloguePins=PINS,
             g750mTargets=len(targets),listedTargetsWithCoordinate=sum(row["positionJ2000"] is not None for row in report),
             targetsWithSameTilePair=[row["target"] for row in report if row.get("sameTileMatchedCandidates")],
             centerWithinFitsVerified=False, profilesMeasured=False, rows=report)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(out,f,indent=2,allow_nan=False)
        f.write("\n")
    print(out["g750mTargets"],out["listedTargetsWithCoordinate"],out["targetsWithSameTilePair"])


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
