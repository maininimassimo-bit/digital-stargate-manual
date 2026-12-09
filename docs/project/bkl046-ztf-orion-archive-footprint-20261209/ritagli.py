"""Retrieve small science/mask FITS only for positions covered by IBE."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

POINTS = {"pair-a": (84.12200740644994, -3.10145101775245),
          "pair-b": (84.08393113642676, -3.04372429611739)}

ROOT = Path(__file__).parent
BASE = "https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci"


def fetch(item):
    point, visit, kind = item
    obj = f"ztf_{visit}_000408_zr_c08_o_q1_{kind}.fits"
    base = f"{BASE}/{visit[:4]}/{visit[4:8]}/{visit[8:]}/{obj}"
    pos = ",".join(map(str, POINTS[point]))
    trials = []
    for size, zipped in (("70arcsec", "false"), ("90arcsec", "true")):
        url = base + "?" + urlencode(dict(center=pos, size=size, gzip=zipped), safe=",")
        try:
            with urlopen(Request(url, headers={"Cache-Control": "no-cache"}), timeout=20) as resp:
                data = resp.read(1000001)
                status = resp.status
        except HTTPError as exc:
            trials.append(dict(url=url, status=exc.code))
            continue
        except (URLError, TimeoutError) as exc:
            trials.append(dict(url=url, error=type(exc).__name__))
            continue
        if data.startswith(b"\x1f\x8b") and len(data) < 1000001:
            import gzip
            import io
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as handle:
                data = handle.read(1000001)
        if not (data.startswith(b"SIMPLE  =") and len(data) <= 1000000 and len(data) % 2880 == 0):
            trials.append(dict(url=url, status=status, validFits=False))
            continue
        filename = f"{point}-{obj}"
        with (ROOT / filename).open("xb") as writer:
            writer.write(data)
        trials.append(dict(url=url, status=status, sha256=sha256(data).hexdigest(),
                           bytes=len(data), file=filename))
        break
    return dict(point=point, visit=visit, product=kind, trials=trials)


def main():
    report = json.loads((ROOT / "footprints.json").read_bytes())
    jobs = [(r["name"], v, kind) for r in report["responses"] if r["name"] in ("pair-a", "pair-b")
            for v in r["visits"] for kind in ("sciimg", "mskimg")]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(fetch, jobs))
    with (ROOT / "cutouts.json").open("x", encoding="utf-8") as writer:
        json.dump(results, writer, sort_keys=True, indent=2)
    for result in results:
        print(result["point"], result["visit"], result["product"],
              [t.get("status", t.get("error")) for t in result["trials"]])


if __name__ == "__main__":
    main()
