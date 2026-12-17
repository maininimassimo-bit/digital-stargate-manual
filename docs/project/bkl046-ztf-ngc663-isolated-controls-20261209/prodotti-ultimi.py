"""Retrieve the three frozen ZTF products for each NGC 663 exposure."""
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).parent
BASE = "https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci"
KINDS = ("sciimg", "mskimg", "sciimgdaopsfcent")


def retrieve(job):
    row, kind, center = job
    ref = row["filefracday"]
    leaf = f"ztf_{ref}_{int(row['field']):06d}_zr_c{int(row['ccdid']):02d}_o_q{int(row['qid'])}_{kind}.fits"
    base = f"{BASE}/{ref[:4]}/{ref[4:8]}/{ref[8:]}/{leaf}"
    coord = ",".join(map(str, center))
    coord_deg = ",".join(f"{angle:.8f}" for angle in center)
    def clipped(size, compress):
        return base + "?" + urlencode(dict(center=coord_deg, size=size, gzip=compress),safe=",")
    urls = (base + "?download=true&gzip=false", base + "?dl=true", base + "?download") if kind == KINDS[2] else (
        clipped("47arcmin","false"), clipped("48arcmin","1"), clipped("2850arcsec","0"))
    attempts = []
    limit = 55000 if kind == KINDS[2] else 60 * 1024 * 1024
    for url in urls:
        try:
            with urlopen(Request(url, headers={"Cache-Control": "no-cache"}), timeout=28) as reply:
                if reply.status != 200 or urlparse(reply.geturl()).hostname not in ("irsa.ipac.caltech.edu","irsawebops2.ipac.caltech.edu"):
                    raise ValueError("Unexpected archive endpoint")
                data = reply.read(limit + 1)
        except HTTPError as exc:
            attempts.append(dict(url=url, status=exc.code, headers={k:exc.headers.get(k) for k in ("Server","Content-Type","Retry-After","X-Mitmproxy-Blocked-Reason") if exc.headers.get(k)}))
            continue
        except (URLError, TimeoutError) as exc:
            attempts.append(dict(url=url, error=type(exc).__name__))
            continue
        if data.startswith(b"\x1f\x8b") and len(data) <= limit:
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as handle:
                data = handle.read(limit + 1)
        if not (data.startswith(b"SIMPLE  =") and len(data) <= limit and len(data) % 2880 == 0):
            attempts.append(dict(url=url, status=200, fitsSignature=False))
            continue
        with (ROOT / leaf).open("xb") as writer:
            writer.write(data)
        attempts.append(dict(url=url, status=200, file=leaf, bytes=len(data), sha256=sha256(data).hexdigest()))
        break
    return dict(visit=ref, product=kind, attempts=attempts)


def main(cohort_sha):
    blob = (ROOT / "coorte-r4.json").read_bytes()
    if sha256(blob).hexdigest() != cohort_sha:
        raise ValueError("Published cohort hash differs")
    cohort = json.loads(blob)
    raw = (ROOT / "protocollo-r4.json").read_bytes()
    if sha256(raw).hexdigest() != cohort["planSha256"]:
        raise ValueError("Frozen plan differs")
    rules = json.loads(raw)
    if sum(cohort["catalogCandidateCounts"]) < rules["pairSelection"]["minimumTotal"] or min(
        cohort["catalogCandidateCounts"]) < rules["pairSelection"]["minimumPerBand"]:
        raise ValueError("Catalog support floor not met")
    original = json.loads((ROOT / "prodotti-cumulativi.json").read_bytes())
    if original["cohortSha256"] != cohort_sha:
        raise ValueError("Original acquisition binding differs")
    obtained = {(item["visit"],item["product"]) for item in original["products"]
                if any(a.get("file") for a in item["attempts"])}
    jobs = [(row, kind, rules["centerDegrees"]) for row in cohort["selected"]["visits"] for kind in KINDS
            if (row["filefracday"],kind) not in obtained]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(retrieve, jobs))
    with (ROOT / "prodotti-ultimi.json").open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(dict(cohortSha256=cohort_sha, products=results), writer, sort_keys=True, indent=2)
        writer.write("\n")
    for result in results:
        print(result["visit"], result["product"], [a.get("status", a.get("error")) for a in result["attempts"]])


if __name__ == "__main__":
    main(sys.argv[1])
