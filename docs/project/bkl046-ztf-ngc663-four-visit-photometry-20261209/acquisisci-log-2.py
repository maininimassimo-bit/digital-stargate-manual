"""Retrieve the original observing log for each frozen exposure."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).parent
COHORT = "216ad6fd995d7a315a8c1f1bd44c840bf2c9f66b9fccbcf916d92f7bbd07ecc9"


def fetch(row):
    ref = row["filefracday"]
    leaf = f"ztf_{ref}_000807_zr_c05_o_q1_sciimlog.txt"
    raw_url = f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/{ref[:4]}/{ref[4:8]}/{ref[8:]}/{leaf}"
    attempts = []
    for query in ("?dl=1", "?download=true", "?raw=1", "?gzip=0"):
        url = raw_url + query
        try:
            with urlopen(Request(url,headers={"Cache-Control":"no-cache"}),timeout=20) as res:
                raw = res.read(500001)
        except (HTTPError, URLError, TimeoutError) as err:
            attempts.append(dict(url=url, error=getattr(err,"code",type(err).__name__)))
            continue
        if not raw or len(raw)>500000 or b"FWHM" not in raw or raw.lstrip().startswith(b"<"):
            attempts.append(dict(url=url, error="UNEXPECTED_CONTENT"))
            continue
        with (ROOT / leaf).open("xb") as writer:
            writer.write(raw)
        attempts.append(dict(url=url, file=leaf, bytes=len(raw), sha256=sha256(raw).hexdigest(),
                             fwhmLines=[ln for ln in raw.decode("utf-8","replace").splitlines() if "FWHM" in ln]))
        break
    return dict(visit=ref, attempts=attempts)


def main():
    frozen = (ROOT / "coorte-r4.json").read_bytes()
    if sha256(frozen).hexdigest() != COHORT:
        raise ValueError("Frozen cohort differs")
    rows = json.loads(frozen)["selected"]["visits"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        report = list(pool.map(fetch,[r for r in rows if r["filefracday"] in ("20180901401736","20180916409560")]))
    with (ROOT / "log-acquisizione-2.json").open("x",encoding="utf-8") as writer:
        json.dump(report,writer,sort_keys=True,indent=2)
    for result in report:
        print(result["visit"],[a.get("error",a.get("file")) for a in result["attempts"]])


if __name__ == "__main__":
    main()
