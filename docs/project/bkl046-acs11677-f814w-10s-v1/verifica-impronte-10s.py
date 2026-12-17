"""Select geometrically comparable 10 s/deep F814W exposures of GO-11677."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from itertools import combinations
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfileobj
import sys
from urllib.request import urlopen

base = Path(__file__).resolve().parent
census = Path(r"O:\BKL046-ACS-11677-estensione-v1\censimento.json")
geom = run_path(r"O:\BKL046-NGC104-controlli-positivi-v1\verifica-geometria-flt.py")
fits, WCS = geom["fits"], geom["WCS"]
included_visits = ("jb6v04", "jb6v10", "jb6v16", "jb6v22")
previous = Path(r"O:\BKL046-ACS11677-F814W-controllo-v1")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def acquire(item, verify):
    product = item["files"]["FLC"]
    root = item["root"]
    name = root + "_flc.fits"
    assert product["leaf"] == name
    path = (previous if item["seconds"] >= 1000 else base) / "flc" / name
    url = f"https://stpubdata.s3.amazonaws.com/hst/public/jb6v/{root}/{name}"
    if not verify and item["seconds"] < 1000 and not path.exists():
        temporary = path.with_suffix(".partial")
        with urlopen(url, timeout=50) as stream, temporary.open("xb") as f:
            assert stream.geturl() == url and int(stream.headers["Content-Length"]) == product["bytes"]
            copyfileobj(stream, f, 1024*1024)
    else:
        temporary = path
    assert temporary.stat().st_size == product["bytes"]
    with fits.open(temporary, memmap=False) as hdus:
        hdus.verify("exception")
        h = hdus[0].header
        assert h["ROOTNAME"].lower() == root and h["ASN_ID"].lower() == item["association"]
        assert h["PROPOSID"] == 11677 and h["EXPTIME"] == item["seconds"]
        assert "F814W" in (h["FILTER1"], h["FILTER2"]) and h["EXPFLAG"] == "NORMAL"
        assert h["DETECTOR"] == "WFC" and not h["SUBARRAY"]
        planes = {}
        for sci in (hdu for hdu in hdus if hdu.name == "SCI"):
            chip = sci.header["CCDCHIP"]
            wcs = WCS(sci.header, fobj=hdus)
            assert sci.shape == (2048, 4096) and wcs.has_celestial and wcs.has_distortion and chip not in planes
            planes[chip] = (wcs, 4096, 2048)
        assert set(planes) == {1, 2}
        info = dict(file=name, url=url, sha256=digest(temporary), bytes=temporary.stat().st_size,
                    seconds=item["seconds"], visit=item["visit"], gain=h["CCDGAIN"], epochMjd=h["EXPSTART"])
    if temporary != path:
        temporary.rename(path)
    return root, info, planes


def common(a, b):
    measured = geom["sample"](a, b)
    total = sum(r["originPoints"] for r in measured.values())
    hits = sum(r["originPoints"] - r["outside"] for r in measured.values())
    return [hits, total]


def main():
    verify = sys.argv[1:] == ["--verify"]
    assert verify or not sys.argv[1:]
    if not verify:
        (base / "flc").mkdir(exist_ok=True)
    source = json.loads(census.read_bytes())
    selected = []
    historical = previous / "impronte-f814w-11677.json"
    old = json.loads(historical.read_bytes())
    deep = {t["roots"][2] for t in old["rankedThreeVisitTrials"][:3]}
    assert len(deep) == 3
    for visit in included_visits:
        short, = [r for r in source["exposures"] if r.get("visit")==visit and r.get("band")=="F814W"
                  and r.get("state")=="NORMAL" and r.get("seconds")==10 and "FLC" in r.get("files", {})]
        selected.append(short)
    selected.extend(r for r in source["exposures"] if r.get("root") in deep)
    assert len(selected) == 7
    with ThreadPoolExecutor(4) as pool:
        loaded = list(pool.map(lambda item: acquire(item, verify), selected))
    inventory = {root: info for root, info, _ in loaded}
    assert all(inventory[r]["sha256"]==old["inventory"][r]["sha256"] for r in deep)
    wcs = {root: planes for root, _, planes in loaded}
    overlap = {}
    for a,b in combinations(wcs, 2):
        overlap[a,b] = [common(wcs[a], wcs[b]), common(wcs[b], wcs[a])]
    pairs = [dict(roots=k, covered=v) for k,v in overlap.items()]
    ranked = []
    for a,b in combinations((r for r,v in inventory.items() if v["seconds"]==10), 2):
        for long in (r for r,v in inventory.items() if v["seconds"]>=1000):
            if len({inventory[r]["visit"] for r in (a,b,long)}) != 3:
                continue
            coverage = [n/d for k in ((a,b),(a,long),(b,long))
                        for n,d in (overlap.get(k) or overlap[k[::-1]])]
            ranked.append(dict(roots=[a,b,long], minimumCoverage=min(coverage)))
    ranked.sort(key=lambda r: (-r["minimumCoverage"], r["roots"]))
    report = dict(censusSha256=digest(census),program=11677,filter="F814W",
                  historicalFootprintSha256=digest(historical), selection="Four 10-second references and three already measured long exposures",
                  inventory=inventory,coverage=pairs,rankedThreeVisitTrials=ranked,
                  threshold=.6,astrometryMeasured=False,photometryMeasured=False,scientificClosures=0)
    out = base / "impronte-f814w-11677-10s.json"
    body = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False)+"\n").encode()
    if verify:
        assert out.read_bytes()==body
    else:
        with out.open("xb") as f:f.write(body)
    print(json.dumps(ranked[:6]))


if __name__ == "__main__":
    main()
