import csv
from hashlib import md5, sha256
from gzip import decompress
from io import BytesIO, StringIO
import json
import math
from pathlib import Path
import re
import sys
from zipfile import ZipFile

here = Path(__file__).parent
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)
site, = sys.argv[1:]
sys.path.insert(0, site)
import numpy as np
from astropy.io import fits


def read(name):
    raw = (here / name).read_bytes()
    if sha256(raw).hexdigest() != plan["pins"][name]:
        raise ValueError(f"Pin differs: {name}")
    return raw


def catalogue_ids(name):
    content = read(name).decode()
    if "GaiaEDR3" not in content or "J/MNRAS/503/3660" not in content:
        raise ValueError("Unexpected calibrator catalogue")
    return {value for r in content.splitlines() if (value := r.strip()) and re.fullmatch(r"[0-9]{17,19}", value)}


spss, pvl = catalogue_ids("table1.tsv"), catalogue_ids("table7.tsv")
if len(spss) < 105 or len(pvl) < 45:
    raise ValueError("Incomplete calibrator IDs")
excluded = spss | pvl | {plan["correctionSpss115"]} | set(plan["excludeAnchors"])
eligible, total_fits = {}, 0
with ZipFile(BytesIO(read("ngsl-v2.zip"))) as archive:
    for name in sorted(archive.namelist()):
        if not name.lower().endswith(".fits"):
            continue
        total_fits += 1
        raw = archive.read(name)
        with fits.open(BytesIO(raw), memmap=False) as image:
            head = image[0].header
            if (head.get("TELESCOP") != "HST" or head.get("INSTRUME") != "STIS"
                    or head.get("APERTURE") != "52X0.2" or head.get("DATAQUAL", "").lower() != "good"):
                continue
            hip = head.get("HIPP")
            offset = head.get("OFFSETPX")
            if not isinstance(hip, int) or hip <= 0 or offset is None or abs(float(offset)) > plan["maxSlitOffsetPixels"]:
                continue
            wave = image[1].data["WAVELENGTH"]
            lo, hi = plan["coverageNm"]
            if not len(wave) or float(min(wave)) > 10*lo or float(max(wave)) < 10*hi:
                continue
            flux = image[1].data["FLUX"]
            if np.any(np.diff(wave) <= 0):
                continue
            bands = []
            for lo, hi in plan["hstColorWindowsNm"]:
                x = np.r_[10*lo, wave[(wave > 10*lo) & (wave < 10*hi)], 10*hi]
                values = np.interp(x, wave, flux)
                bands.append(float(np.trapezoid(values, x)/(10*(hi-lo))))
            if not all(math.isfinite(b) and b > 0 for b in bands):
                continue
            color = -2.5*math.log10(bands[0]/bands[1])
            eligible.setdefault(hip, []).append({
                "hstColorProxy": color,
                "hip": hip, "member": name, "hstSha256": sha256(raw).hexdigest(),
                "target": head["TARGNAME"], "offsetPixels": offset, "hubbleObservationDate": head["OBSDATE"],
            })
unambiguous = {hip: rows[0] for hip, rows in eligible.items() if len(rows) == 1}
if len(unambiguous) < 50:
    raise ValueError("Unexpected NGSL coverage")
packed = read("gedr3-hipparcos.csv.gz")
md5_receipt = (here / "gedr3-md5.txt").read_text().split()
if md5_receipt != [plan["crossmatchMd5"], "Hipparcos2BestNeighbour.csv.gz"] or md5(packed).hexdigest() != plan["crossmatchMd5"]:
    raise ValueError("Official crossmatch MD5 differs")
rows = list(csv.DictReader(StringIO(decompress(packed).decode("ascii"))))
if len(rows) != 99525:
    raise ValueError("Unexpected EDR3 crossmatch row count")
per_hip = {}
for r in rows:
    key = int(r["original_ext_source_id"])
    if key not in unambiguous:
        continue
    if not r["source_id"].isdigit():
        raise ValueError("Invalid Gaia source ID")
    per_hip.setdefault(key, []).append(r)

eligible_color = {i: [] for i in range(len(plan["colorEdges"])-1)}
observed_exclusions = 0
all_exclusion_candidates = []
for hip, candidates in sorted(per_hip.items()):
    if len(candidates) != 1:
        continue
    r = candidates[0]
    if int(r["number_of_neighbours"]) != 1:
        continue
    source = r["source_id"]
    if source in excluded:
        observed_exclusions += 1
        all_exclusion_candidates.append({"hip": hip, "gaiaSourceId": source,
                                        "spss": source in spss, "pvl": source in pvl})
        continue
    color = unambiguous[hip]["hstColorProxy"]
    for i, (lo, hi) in enumerate(zip(plan["colorEdges"][:-1], plan["colorEdges"][1:])):
        if lo <= color < hi:
            eligible_color[i].append(unambiguous[hip] | {
                "gaiaEdr3SourceId": source,
                "catalogueSeparationArcsec": float(r["angular_distance"]),
            })
            break
selected = []
eligible_counts = {}
for i, group in eligible_color.items():
    eligible_counts[i] = len(group)
    selected.extend(sorted(group, key=lambda x: (abs(x["offsetPixels"]), x["hip"]))[:plan["maxPerColorBin"]])
if len({r["gaiaEdr3SourceId"] for r in selected}) != len(selected):
    raise ValueError("Duplicate Gaia identity in selected cohort")
print(json.dumps({
    "schema": plan["schema"], "protocolSha256": sha256(plan_bytes).hexdigest(),
    "crossmatchBulkSha256": sha256(packed).hexdigest(), "crossmatchRows": len(rows),
    "dr3SourceIdentityVerified": False,
    "archiveFits": total_fits, "usableUniqueHipBeforeMatch": len(unambiguous),
    "matchedHip": len(per_hip), "excludedCalibratorMatches": observed_exclusions,
    "spssIds": len(spss), "pvlIds": len(pvl), "excludedMatches": all_exclusion_candidates,
    "eligibleByColorBin": eligible_counts, "selected": selected,
    "gaiaCalibrationHoldoutProven": False, "xpCoefficientsAcquired": False, "nativeCalls": 0,
    "scientificClosures": 0,
}, indent=2, sort_keys=True, allow_nan=False))
