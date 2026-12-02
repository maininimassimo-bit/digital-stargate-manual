from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
from urllib.request import Request, urlopen

from cerca_campi_mast import invoke

src, out = map(Path, sys.argv[1:])
selections = {"NGC6752": {"9453", "10775", "10459"}, "NGC6362": {"10775"}}
wanted = {"ROOTNAME", "PROPOSID", "TARGNAME", "FILTER1", "FILTER2", "EXPTIME",
          "EXPFLAG", "APERTURE", "CCDGAIN", "SUBARRAY", "ASN_ID", "POSTARG1", "POSTARG2"}
roots = {}
for field, proposals in selections.items():
    cone = (src / f"{field}-cone-response.json").read_bytes()
    (out / f"{field}-cone-response.json").write_bytes(cone)
    rows = json.loads(cone)["data"]
    parents = {str(r["obsid"]): str(r["proposal_id"]) for r in rows
               if str(r["proposal_id"]) in proposals and r["obs_collection"] == "HST"
               and r["instrument_name"] == "ACS/WFC" and r["filters"] == "F606W"
               and r["dataRights"] == "PUBLIC"}
    if not parents:
        raise ValueError(f"No parent rows: {field}")
    if field == "NGC6362":
        raw = (src / f"{field}-products-response.json").read_bytes()
        (out / f"{field}-products-response.json").write_bytes(raw)
        products = json.loads(raw)["data"]
    else:
        products, _ = invoke(out, field + "-selected-products", "Mast.Caom.Products",
                              {"obsid": ",".join(sorted(parents, key=int))})
    for row in products:
        name = row.get("productFilename") or ""
        prop = parents.get(str(row.get("parent_obsid")))
        if prop and re.fullmatch(r"[a-z0-9]{9}_flc\.fits", name):
            key = field, name[:9]
            if roots.setdefault(key, int(prop)) != int(prop):
                raise ValueError(f"Conflicting proposal: {key}")

def read_header(item):
    (field, root), proposal = item
    url = f"https://stpubdata.s3.amazonaws.com/hst/public/{root[:4]}/{root}/{root}_flc.fits"
    req = Request(url, headers={"Range": "bytes=0-28799", "Accept-Encoding": "identity"})
    try:
        with urlopen(req, timeout=16) as response:
            if response.status != 206 or not re.fullmatch(r"bytes 0-28799/\d+", response.headers.get("Content-Range", "")):
                raise ValueError("Unexpected HTTP range")
            raw = response.read(28801)
        if len(raw) != 28800 or not raw.startswith(b"SIMPLE  ="):
            raise ValueError("Unexpected FITS bytes")
        h = {}
        for pos in range(0, len(raw), 80):
            card = raw[pos:pos+80].decode("ascii")
            key = card[:8].strip()
            if key == "END":
                break
            if key in wanted and card[8:10] == "= ":
                value = card[10:].strip()
                h[key] = value[1:].split("'")[0].strip() if value.startswith("'") else value.split("/")[0].strip()
        else:
            raise ValueError("Primary END absent")
        if h["ROOTNAME"].lower() != root or int(h["PROPOSID"]) != proposal or "F606W" not in (h["FILTER1"], h["FILTER2"]):
            raise ValueError("FITS identity mismatch")
        if wanted - h.keys():
            raise ValueError(f"Missing cards: {sorted(wanted - h.keys())}")
        (out / f"{field}-{root}.bin").write_bytes(raw)
        return {"field":field,"root":root,"proposal":proposal,"url":url,"sha256":sha256(raw).hexdigest(),
                "header":h}
    except (OSError, ValueError, KeyError) as error:
        return {"field":field,"root":root,"proposal":proposal,"url":url,"error":str(error)}

with ThreadPoolExecutor(max_workers=8) as pool:
    rows = list(pool.map(read_header, sorted(roots.items())))
groups = defaultdict(list)
for row in rows:
    if "header" in row:
        h = row["header"]
        groups[(row["field"], row["proposal"], h["ASN_ID"], float(h["POSTARG1"]), float(h["POSTARG2"]))].append(h)
summary = []
for (field, prop, assoc, x, y), headers in sorted(groups.items()):
    counts = Counter(float(h["EXPTIME"]) for h in headers if h["EXPFLAG"] == "NORMAL" and h["CCDGAIN"] == "2" and h["SUBARRAY"] == "F")
    passing = [[s,l] for s in sorted(counts) for l in sorted(counts)
               if s > 0 and l/s >= 5 and counts[s] >= 2 and counts[l] >= 2]
    summary.append({"field":field,"proposal":prop,"association":assoc,"nominalOffset":[x,y],"durations":dict(counts),"passingPairs":passing})
report={"selections":{f:sorted(p) for f,p in selections.items()},"exposures":rows,"groups":summary,
        "headerErrors":sum("error" in row for row in rows),"scientificClosures":0,"sciencePixelsAnalyzed":False}
(out / "screening.json").write_text(json.dumps(report,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({"roots":len(roots),"groups":len(groups),"errors":report["headerErrors"],
                  "passing":[g for g in summary if g["passingPairs"]]},sort_keys=True))