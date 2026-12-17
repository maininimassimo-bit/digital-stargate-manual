"""Collect verified public PSF and photometric calibration inputs for Cygnus."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import urlopen


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def metric(raw, pattern):
    hits = re.findall(pattern, raw)
    if len(hits) != 1:
        raise ValueError("Missing pipeline log calibration metric")
    return hits[0]


def fetch(url, host, cap):
    status = []
    for _ in range(2):
        try:
            with urlopen(url, timeout=30) as reply:
                if reply.status != 200 or urlparse(reply.geturl()).hostname != host:
                    raise ValueError("Unexpected archive response")
                raw = reply.read(cap + 1)
            if not raw or len(raw) > cap:
                raise ValueError("Archive payload outside bounds")
            return raw, status
        except HTTPError as exc:
            status.append(f"HTTP {exc.code}")
            if exc.code < 500:
                break
        except (URLError, TimeoutError) as exc:
            status.append(type(exc).__name__)
    return None, status


def main(archive, runtime, output):
    root = Path(__file__).parent
    authority = "3c58a97c7a4d9069627ad6ce4b79e08fc205c053f26c65bf73d2ac0d9c64c4d0"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    manifest = json.loads(pinned(archive / "acquisizione.json", plan["manifestSha256"]))
    before = json.loads(pinned(archive / "piano.json", plan["priorPlanSha256"]))
    if before["instrumentGroup"] != [plan["field"], plan["ccd"], plan["quadrant"]] or before["center"] != plan["center"]:
        raise ValueError("Cygnus prior scope changed")
    if manifest["planSha256"] != plan["priorPlanSha256"] or [r["filefracday"] for r in before["nights"]] != plan["visits"]:
        raise ValueError("Cygnus visit scope changed")
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits

    existing = {(row["referenceId"], row["role"]): row for row in manifest["inputs"]}
    if len(existing) != len(manifest["inputs"]) or set(existing) != {(v, r) for v in plan["visits"] for r in ("science","mask")}:
        raise ValueError("Stored input inventory changed")
    science = {}
    for ref in plan["visits"]:
        for role in ("science", "mask"):
            row = existing[ref, role]
            raw = pinned(archive / "ritagli" / row["path"], row["sha256"])
            if len(raw) != row["bytes"]:
                raise ValueError("Stored FITS size differs")
            with fits.open(BytesIO(raw), memmap=False) as image:
                header = image[0].header
                if header["FIELDID"] != 768:
                    raise ValueError("Stored FITS field differs")
                if role == "science":
                    if (header["CCDID"], header["QID"], header["FILTER"], header["EXPTIME"]) != (2, 4, "ZTF_r", 30.0):
                        raise ValueError("Stored science identity differs")
                    science[ref] = float(header["MAGZP"])

    def preserve(path, raw):
        if path.exists():
            if path.read_bytes() != raw:
                raise ValueError(f"Existing archive member differs: {path.name}")
            return
        with path.open("xb") as file:
            file.write(raw)

    def acquire_product(ref, kind):
        stem = f"ztf_{ref}_000768_zr_c02_o_q4"
        leaf = f"{stem}_{kind}"
        url = f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/{ref[:4]}/{ref[4:8]}/{ref[8:]}/{leaf}"
        local = root / leaf
        raw, failures = (local.read_bytes(), []) if local.exists() else fetch(url, "irsa.ipac.caltech.edu", 4 * 1024 * 1024)
        row = dict(ref=ref, product=kind, url=url, failedAttempts=failures, acquired=raw is not None)
        if raw is None:
            return row
        if kind == "sciimgdaopsfcent.fits":
            with fits.open(BytesIO(raw), memmap=False) as hdus:
                hdus.verify("exception")
                image, header = hdus[0].data, hdus[0].header
                if image.shape != (23, 23) or not np.isfinite(image).all() or abs(image.sum()-1) > 1e-5 \
                        or header["PIXELSUM"] != 1 or np.unravel_index(image.argmax(), image.shape) != (11, 11) \
                        or -np.minimum(image, 0).sum() > .02:
                    raise ValueError("Unsupported central PSF")
                row["fwhmPix"] = float(header["FWHM"])
        else:
            if not any(f"/{name}".encode() in raw for name in (stem + ".fits", stem.removesuffix("_q4") + ".fits")) or b"inpquadimg" not in raw:
                raise ValueError("Log provenance differs")
            fwhm, noise = map(float, metric(raw, rb"mag-limit from semi-empirical formula = [-\d.]+ mag "
                                            rb"\(inputs: zp=0 mag, fwhm=([\d.]+) pix, snrlim=5, sigmapix=([\d.]+) DN"))
            zp = float(metric(raw, rb"absolute photometric calibration zero point = ([\d.]+) mag"))
            if not fwhm > 0 or not noise > 0 or abs(zp - science[ref]) > 1e-5:
                raise ValueError("Photometric log differs from pinned image")
            row.update(zpMag=zp, fwhmPix=fwhm, sigmaPixDn=noise)
        preserve(root / leaf, raw)
        row.update(leaf=leaf, sha256=sha256(raw).hexdigest(), bytes=len(raw))
        return row

    def acquire_catalog():
        host = "catalogs.mast.stsci.edu"
        params = dict(ra=plan["center"][0], dec=plan["center"][1], radius=plan["catalogRadiusDeg"],
                      **{"nDetections.gte": 3, "nr.gte": 2}, pagesize=plan["pageSize"],
                      columns="[" + ",".join(plan["columns"]) + "]")
        url = f"https://{host}/api/v0.1/panstarrs/dr2/mean.csv?" + urlencode(params)
        local = root / "ps1.csv"
        raw, failures = (local.read_bytes(), []) if local.exists() else fetch(url, host, 32 * 1024 * 1024)
        if raw is None:
            return dict(url=url, acquired=False, failedAttempts=failures)
        reader = csv.DictReader(StringIO(raw.decode("utf-8-sig")))
        catalog = list(reader)
        if reader.fieldnames != plan["columns"] or not 1 <= len(catalog) < plan["pageSize"] \
                or len({row["objID"] for row in catalog}) != len(catalog) \
                or not all(row["objID"].isdigit() for row in catalog):
            raise ValueError("PS1 catalog has missing, duplicated or truncated rows")
        count_params = {key: value for key, value in params.items() if key not in {"pagesize", "columns"}}
        count_url = f"https://{host}/api/v0.1/panstarrs/dr2/mean/count.json?" + urlencode(count_params)
        count_raw, count_failures = fetch(count_url, host, 64 * 1024)
        count = json.loads(count_raw) if count_raw is not None else None
        preserve(root / "ps1.csv", raw)
        return dict(url=url, acquired=True, leaf="ps1.csv", failedAttempts=failures, rows=len(catalog),
                    bytes=len(raw), sha256=sha256(raw).hexdigest(), countUrl=count_url,
                    countResponse=count, countFailedAttempts=count_failures)

    with ThreadPoolExecutor(max_workers=5) as pool:
        catalog = pool.submit(acquire_catalog)
        pending = [pool.submit(acquire_product, ref, kind) for ref in plan["visits"] for kind in plan["archiveProducts"]]
        products = [job.result() for job in pending]
        catalog = catalog.result()
    by_id = {(row["ref"], row["product"]): row for row in products}
    verified = [ref for ref in plan["visits"] if all(by_id[ref, kind]["acquired"] for kind in plan["archiveProducts"])]
    for ref in verified:
        if abs(by_id[ref, "sciimgdaopsfcent.fits"]["fwhmPix"] - by_id[ref, "sciimlog.txt"]["fwhmPix"]) > 1e-7:
            raise ValueError("PSF and pipeline log FWHM differ")
    report = dict(schema=plan["schema"], protocolSha256=authority, catalog=catalog, products=products,
                  verifiedInputVisits=verified, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
