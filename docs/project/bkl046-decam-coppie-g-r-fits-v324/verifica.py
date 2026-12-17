"""Qualify frozen DECam g/r candidates on a common detector."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import warnings
from urllib.request import Request, urlopen

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT.parent / "BKL046-ACS-WFC-runtime-7.2.0"))
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

DATA = Path("U:/coordinatore-r4-bkl046/BKL046-DECam-90s-FITS-v1")
API = "https://astroarchive.noirlab.edu/api/"
KEYS = ("EXPNUM", "DATE-OBS", "OBSID", "FILTER", "EXPTIME", "PROCTYPE", "PLVER")
PLAN_SHA = "970af87947dff4db7dc414da00a53b034d31f9b4db8a13d2a179aac1abd2daf5"

def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def record(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if path.exists():
        pinned(path, sha256(raw).hexdigest())
    else:
        with path.open("xb") as stream:
            stream.write(raw)
    return sha256(raw).hexdigest()

def acquire(task):
    visit, ccd, kind, product = task
    stem = ROOT / f"{visit}-{kind}"
    md5 = product["md5sum"]
    if not re.fullmatch("[0-9a-f]{32}", md5):
        raise ValueError(md5)
    payload = {
        "outfields": ["md5sum", "archive_filename", "hdu:hdu_idx", "hdu:EXTNAME",
                      "hdu:CCDNUM", "hdu:NAXIS1", "hdu:NAXIS2"],
        "search": [["instrument", "decam"], ["proc_type", "instcal"], ["md5sum", md5]],
    }
    query = stem.with_suffix(".query.json")
    record(query, payload)
    result = stem.with_suffix(".hdu.json")
    if result.exists():
        rows = json.loads(result.read_bytes())
    else:
        request = Request(API + "adv_search/find/?rectype=hdu&limit=100",
                          query.read_bytes(), {"Content-Type": "application/json"})
        with urlopen(request, timeout=100) as response:
            rows = json.load(response)
    if rows[0]["PARAMETERS"]["json_payload"] != payload:
        raise ValueError(f"Query echo differs for {visit} {kind}")
    matches = [
        row for row in rows[1:] if row.get("hdu:EXTNAME") == ccd
        and row.get("md5sum") == md5 and row.get("archive_filename") == product["archive_filename"]
    ]
    if len(matches) != 1:
        raise ValueError(f"{visit} {kind} {ccd}: {len(matches)} indexed rows")
    result_sha = record(result, rows)
    entry = matches[0]
    hdus = [0, 1 + int(entry["hdu:hdu_idx"])]
    uri = API + f"retrieve/{md5}/?hdus=0,{hdus[1]}"
    image = stem.with_suffix(".fits")
    if image.exists():
        raw = image.read_bytes()
    else:
        with urlopen(Request(uri, headers={"User-Agent": "DigitalStarGate/BKL046"}), timeout=120) as response:
            raw = response.read(32 * 1024**2 + 1)
    if not raw.startswith(b"SIMPLE  =") or len(raw) % 2880 or len(raw) > 32*1024**2:
        raise ValueError(f"Invalid FITS container: {image.name}")
    with fits.HDUList.fromstring(raw, lazy_load_hdus=False) as file:
        primary, detector = file
        h = detector.header
        for key in ("CCDNUM", "NAXIS1", "NAXIS2"):
            if h[key] != int(entry["hdu:" + key]):
                raise ValueError(f"{image.name}: invalid {key}")
        if detector.name != ccd or primary.header["FILTER"] != product["ifilter"]:
            raise ValueError(f"Filter or detector mismatch: {image.name}")
        identity = {key: primary.header[key] for key in KEYS}
        checks = [dict(datasum=hdu.verify_datasum(), checksum=hdu.verify_checksum())
                  for hdu in file]
    if not image.exists():
        with image.open("xb") as output:
            output.write(raw)
    meta = dict(file=image.name, bytes=len(raw), sha256=sha256(raw).hexdigest(),
                archiveMd5=md5, sourceUrl=uri, requestedHdus=hdus, identity=identity,
                querySha256=sha256(query.read_bytes()).hexdigest(), indexSha256=result_sha,
                fitsChecksumCodes=checks)
    print(visit, ccd, kind, len(raw), flush=True)
    return visit, kind, meta

def validate_band(root, products, ccd, band, positions):
    if products["sci"]["identity"] != products["dq"]["identity"]:
        raise ValueError(f"SCI/DQ identity mismatch: {band} {ccd}")
    with ExitStack() as stack:
        frames = {}
        for kind, ticket in products.items():
            raw = pinned(root / ticket["file"], ticket["sha256"])
            frame = stack.enter_context(fits.HDUList.fromstring(raw))
            if {k: frame[0].header[k] for k in KEYS} != ticket["identity"]:
                raise ValueError(f"Identity mismatch: {ticket['file']}")
            frames[kind] = frame[ccd]
        sci, dq = frames["sci"], frames["dq"]
        if sci.header["CCDNUM"] != dq.header["CCDNUM"] or sci.shape != dq.shape:
            raise ValueError(f"Geometry mismatch: {band} {ccd}")
        if not products["sci"]["identity"]["FILTER"].startswith(band + " "):
            raise ValueError(f"Wrong band: {band} {ccd}")
        sat = [sci.header.get(key) for key in ("SATURATA", "SATURATB")]
        saturation = min(sat) if all(isinstance(s, (int, float)) and np.isfinite(s) and s > 0
                                     for s in sat) else None
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            coords = WCS(sci.header).celestial.all_world2pix(positions, 0)
        data, mask = sci.data, dq.data
        yy, xx = np.mgrid[-11:12, -11:12]
        values = []
        for x, y in coords:
            if not np.isfinite([x, y]).all():
                values.append(dict(xy=None, exclusions=["projection"]))
                continue
            ix, iy = np.rint([x, y]).astype(int)
            row = dict(xy=[float(x), float(y)], exclusions=[])
            reasons = row["exclusions"]
            if not (13 <= x < data.shape[1]-13 and 13 <= y < data.shape[0]-13):
                reasons.append("edges")
            else:
                radius2 = (xx + ix - x)**2 + (yy + iy - y)**2
                use = (radius2 < 36) | ((radius2 >= 49) & (radius2 < 100))
                sci_values = data[iy-11:iy+12, ix-11:ix+12][use]
                dq_values = mask[iy-11:iy+12, ix-11:ix+12][use]
                if not np.isfinite(sci_values).all():
                    reasons.append("nonfinite")
                if np.any(dq_values):
                    reasons.append("dq")
                if saturation is None:
                    reasons.append("saturation_threshold_unavailable")
                elif np.any(sci_values >= saturation):
                    reasons.append("saturated")
            values.append(row)
        return dict(stars=values, saturation=saturation, ccdnum=sci.header["CCDNUM"],
                    wcsWarningCategories=[w.category.__name__ for w in caught])

def main():
    plan = json.loads(pinned(ROOT / "protocollo.json", PLAN_SHA))
    disc = json.loads(pinned(ROOT.parent / "BKL046-DECam-coppie-multibanda-v323" /
                            "rilettura-boresight" / "riscontro.json", plan["discoverySha256"]))
    ap = json.loads(pinned(ROOT.parent / "BKL046-DECam-aperture-pilota-v1" /
                          "riscontro.json", plan["apertureSha256"]))
    gaia = json.loads(pinned(ROOT.parent / "BKL046-DECam-Gaia-astrometria-v1" /
                            "riscontro.json", plan["gaiaSha256"]))
    rdata = json.loads(pinned(DATA / "acquisizione-parziale.json", plan["rInputSha256"]))
    detectors = {row["visit"]: row["detector"] for field in ap["fields"] for row in field["visits"]}
    pairs = [(r, meta["field"], detectors[r], c) for r, meta in sorted(disc["visits"].items())
             for c in meta["candidates"]]
    if len(pairs) != 4:
        raise ValueError("Frozen cohort differs")
    inputs = ROOT / "acquisizione.json"
    if sys.argv[1:] == ["--acquire"]:
        tasks = [(c["visit"], ccd, kind, c[key]) for _, _, ccd, c in pairs
                 for kind, key in (("sci", "science"), ("dq", "dq"))]
        with ThreadPoolExecutor(max_workers=4) as pool:
            acquired = {}
            for visit, kind, item in pool.map(acquire, tasks):
                acquired.setdefault(visit, {})[kind] = item
        record(inputs, acquired)
    elif sys.argv[1:] != ["--offline"]:
        raise ValueError("Use --acquire or --offline")
    raw = inputs.read_bytes()
    acquired = json.loads(raw)
    results = []
    for r, field, ccd, candidate in pairs:
        g = candidate["visit"]
        cohort = [m for f in gaia["fields"] if f["field"] == field
                  for m in f["matches"] if m.get("strictSubset", False)]
        positions = [m["worldDeg"] for m in cohort]
        rband = validate_band(DATA, rdata["visits"][r], ccd, "r", positions)
        gband = validate_band(ROOT, acquired[g], ccd, "g", positions)
        if rband["ccdnum"] != gband["ccdnum"]:
            raise ValueError(f"Cross-band CCDNUM mismatch: {r} {g}")
        stars = [dict(sourceId=m["sourceId"], r=ri, g=gi,
                      bothValid=not (ri["exclusions"] or gi["exclusions"]))
                 for m, ri, gi in zip(cohort, rband.pop("stars"), gband.pop("stars"), strict=True)]
        results.append(dict(field=field, g=g, r=r, ccd=ccd,
                            secondsFromRMidpoint=candidate["secondsFromRMidpoint"],
                            rMetadata=rband, gMetadata=gband, stars=stars,
                            bothValid=sum(s["bothValid"] for s in stars), total=len(stars)))
    result = dict(schema="BKL046_DECAM_GR_COMMON_CCD_RESULT_V1", planSha256=PLAN_SHA,
                  acquisitionSha256=sha256(raw).hexdigest(), pairs=results,
                  chromaticFit=False, scientificClosures=0, pixInsightStarted=False)
    print(record(ROOT / "riscontro.json", result))
    print([(p["field"], p["ccd"], p["bothValid"], p["total"]) for p in results])

if __name__ == "__main__":
    main()

