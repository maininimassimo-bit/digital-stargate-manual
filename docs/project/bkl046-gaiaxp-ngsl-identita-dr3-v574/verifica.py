from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zipfile import ZipFile

here = Path(__file__).parent
cohort_dir = here.parent / "BKL046-GaiaXP-coorte-NGSL-v573"
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)
site, mode = sys.argv[1:]
if mode not in ("capture", "replay"):
    raise ValueError("Invalid acquisition mode")
sys.path.insert(0, site)
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy import units as u


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def query(source, role):
    table, fields = (("gaiadr3", "Source,RAJ2000,DEJ2000,Gmag,BP-RP,VarFlag") if role == "main"
                     else ("xpcont", "Source"))
    params = {"-source": f"I/355/{table}", "Source": source, "-out": fields, "-out.max": "5"}
    url = plan["mirror"] + "?" + urlencode(params)
    path = here / f"{source}-{role}.tsv"
    if mode == "capture" and not path.exists():
        with urlopen(Request(url, headers={"User-Agent": "DigitalStarGate/BKL046"}), timeout=30) as reply:
            raw = reply.read(100001)
        if len(raw) > 100000:
            raise ValueError("Catalogue reply exceeded bound")
        with path.open("xb") as file:
            file.write(raw)
    payload = path.read_bytes()
    text = payload.decode()
    if "#Name: I/355/"+table not in text or "#INFO	request=" not in text:
        raise ValueError("Catalogue identity missing")
    expected = fields.split(",")
    tabular = [l.split("\t") for l in text.splitlines() if l.strip() and not l.startswith("#")]
    records = [row for row in tabular if row[0].strip().isdigit()]
    if records and (len(records) != 1 or records[0][0].strip() != source
                    or len(records[0]) != len(expected)):
        raise ValueError("Unexpected returned DR3 identity")
    return {"table": "I/355/"+table, "requestUrl": url, "sha256": sha256(payload).hexdigest(),
            "found": bool(records), "fields": dict(zip(expected, (x.strip() for x in records[0]))) if records else {}}


cohort = json.loads(read(cohort_dir / "riscontro.json", plan["cohortSha256"]))["selected"]
if len(cohort) != 11 or len({r["gaiaEdr3SourceId"] for r in cohort}) != 11:
    raise ValueError("Unexpected frozen IDs")
with ZipFile(BytesIO(read(cohort_dir / "ngsl-v2.zip", plan["ngslSha256"]))) as archive:
    for row in cohort:
        sample = archive.read(row["member"])
        if sha256(sample).hexdigest() != row["hstSha256"]:
            raise ValueError("Source FITS differs")
        with fits.open(BytesIO(sample), memmap=False) as image:
            head = image[0].header
            if head["EQUINOX"] != 2000.0 or head["HIPP"] != row["hip"] or head["TARGNAME"] != row["target"]:
                raise ValueError("HST source identity differs")
            row["j2000"] = SkyCoord(head["RA"]*u.deg, head["DEC"]*u.deg, frame="fk5", equinox="J2000").icrs


def check(row):
    source = row["gaiaEdr3SourceId"]
    main = query(source, "main")
    xp = query(source, "xp")
    fields = main["fields"]
    separation = None
    if main["found"]:
        sky = SkyCoord(float(fields["RAJ2000"])*u.deg, float(fields["DEJ2000"])*u.deg, frame="icrs")
        separation = float(sky.separation(row["j2000"]).arcsec)
    return {
        "target": row["target"], "hip": row["hip"], "gaiaDr3SourceId": source,
        "dr3Main": main, "dr3Xp": xp, "separationArcsec": separation,
        "identityConfirmed": separation is not None and separation <= plan["maxSeparationArcsec"],
        "xpContinuousListed": xp["found"],
        "coefficientBytesAcquired": False,
    }


with ThreadPoolExecutor(max_workers=2) as pool:
    results = list(pool.map(check, cohort))
print(json.dumps({
    "schema": plan["schema"], "protocolSha256": sha256(plan_bytes).hexdigest(), "candidates": results,
    "identityConfirmed": sum(r["identityConfirmed"] for r in results),
    "xpListedWithIdentityConfirmed": sum(r["identityConfirmed"] and r["xpContinuousListed"] for r in results),
    "calibrationHoldoutFullyEstablished": False, "nativeCalls": 0, "scientificClosures": 0,
}, indent=2, sort_keys=True, allow_nan=False))
