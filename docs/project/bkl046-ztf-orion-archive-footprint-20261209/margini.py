"""Retrieve the IRSA footprint records for the four frozen Orion visits."""
import concurrent.futures
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import urllib.parse
import urllib.request
from urllib.error import HTTPError

VISITS = ("20180904517975", "20181125305405", "20181228317211", "20190107228704")
POINTS = {"control": (83.69, -3.23), "pair-a": (84.12200740644994, -3.10145101775245),
          "pair-b": (84.08393113642676, -3.04372429611739)}
BASE = "https://irsa.ipac.caltech.edu/ibe/search/ztf/products/sci"
WHERE = "field=408 AND ccdid=8 AND qid=1 AND filtercode='zr' AND filefracday IN (" + ",".join(VISITS) + ")"


def fetch(case):
    name, point = case
    query = {"where": WHERE, "ct": "csv"}
    if point:
        query.update(POS=",".join(map(str, point)), INTERSECT="COVERS", SIZE=str(32 / 3600))
    url = BASE + "?" + urllib.parse.urlencode(query)
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache", "User-Agent": "BKL046-archive-footprint/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read(1000001)
            status = resp.status
    except HTTPError as exc:
        body = exc.read(1000001)
        status = exc.code
    if len(body) > 1000000:
        raise ValueError("Unexpected response size")
    path = Path(__file__).parent / (name + ".txt")
    with path.open("xb") as writer:
        writer.write(body)
    return dict(name=name, url=url, status=status, size=len(body), sha256=sha256(body).hexdigest(),
                visits=[v for v in VISITS if v.encode() in body], prefix=body[:270].decode("utf-8", "replace"))


def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(fetch, [("margin-" + name, point) for name, point in POINTS.items()]))
    report = dict(utc=datetime.now(timezone.utc).isoformat(), responses=results)
    path = Path(__file__).parent / "margins.json"
    with path.open("x", encoding="utf-8") as writer:
        json.dump(report, writer, indent=2)
    print(json.dumps(report))


if __name__ == "__main__":
    main()
