"""Check released ESO links and bind the A826 SOF inventory to original and archive names."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen
from xml.etree import ElementTree as ET

root, work, mode, target, runtime = sys.argv[1:]
sys.path.insert(0,runtime)
from astropy.io import fits
root, work, target = map(Path,(root,work,target))
source = root / "BKL046-30Dor-A826-origine-e-archivio-20261204"
detector = root / "BKL046-30Dor-A826-grezzi-IFU24-20261204"
calibration = root / "BKL046-30Dor-A826-mappa-calibrazioni-20261204"
science = root / "BKL046-30Dor-A826-proiezione-IFU24-20261204"
parent = "ADP.2016-07-14T14:17:17.826"
parent_prefix = "ivo://eso.org/ID?"
log_pin = "c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
cals_pin = "3025f88bfc3a35f1007b79944d546cc7638c9a3ef65358cc48f27d5da8ed294e"
raw_pin = "3c2f34e1c4465b6d75f3b1ebde34932946fffc910320ba882c8488ee72b19406"
science_pin = "8e0b180a690bb6c23cffc615c025a68b041ef84d0b18bb4050a072de77e04290"

def digest(data):
    return sha256(data).hexdigest()

def verified(path, hash_):
    result = path.read_bytes()
    if digest(result) != hash_:
        raise ValueError(f"Different content: {path.name}")
    return result

def rows(blob):
    tree = ET.fromstring(blob)
    records = tree.findall(".//{*}RESOURCE/{*}TABLE")
    tables = [t for t in records if t.find(".//{*}TABLEDATA") is not None]
    table, = tables
    fields = [f.attrib["name"] for f in table.findall("{*}FIELD")]
    return [dict(zip(fields,[(v.text or "").strip() for v in node],strict=True))
            for node in table.findall(".//{*}TABLEDATA/{*}TR")]

log = verified(source/"pipeline-A826.log", log_pin).decode()
cals = json.loads(verified(calibration/"riscontro.json",cals_pin))
objects = json.loads(verified(detector/"acquisizione.json",raw_pin))
exposures = json.loads(verified(science/"acquisizione.json",science_pin))
identifiers = [parent]+[r["id"] for r in exposures]+[r["raw"] for r in exposures]
prefix = "https://archive.eso.org/datalink/links?"
if mode not in ("fetch","replay"):
    raise ValueError("Choose fetch or replay explicitly")

def links(ident):
    url = prefix+urlencode({"ID":parent_prefix+ident})
    path = work/(ident.replace(":","-")+".xml")
    if mode == "fetch":
        with urlopen(url,timeout=30) as f:
            blob = f.read(500001)
        if len(blob)>500000:
            raise ValueError("DataLink response exceeds limit")
    else:
        blob = path.read_bytes()
    found = rows(blob)
    self_rows = [r for r in found if r["semantics"]=="#this"]
    if len(self_rows)!=1 or self_rows[0]["ID"]!=parent_prefix+ident:
        raise ValueError(f"DataLink root not verified: {ident}")
    if mode == "fetch":
        with path.open("xb") as f:
            f.write(blob)
    visible = [{k:r[k] for k in ("access_url","semantics","eso_origfile","eso_category","content_type","description")}
               for r in found if "eso_origfile" in r]
    return dict(id=ident,url=url,sha256=digest(blob),relationships=dict(Counter(r["semantics"] for r in found)),
                exactRows=visible)

with ThreadPoolExecutor(max_workers=4) as executor:
    link_sets=list(executor.map(links,identifiers))

exposure_lookup = {r["id"]:r["raw"] for r in exposures}
published = link_sets[0]["exactRows"]
raw_edges = {urlsplit(r["access_url"]).path.rsplit("/",1)[-1] for r in published if r["semantics"]=="#progenitor"}
if not set(exposure_lookup.values()).issubset(raw_edges):
    raise ValueError("Missing expected raw provenance")
single_edges = {urlsplit(r["access_url"]).path.rsplit("/",1)[-1] for r in published}
reference = root/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/(parent.replace(":","-")+".fits")
main_header = fits.getheader(reference)
if main_header["ARCFILE"] != parent+".fits":
    raise ValueError("Unexpected parent archive identity")
if {main_header[f"DCARC{i}"]:main_header[f"PROV{i}"].removesuffix(".fits") for i in range(1,5)} != exposure_lookup:
    raise ValueError("The parent's DCARC/PROV pairing changed")
for r in exposures:
    data = verified(science/r["name"], r["sha256"])
    header = fits.getheader(BytesIO(data))
    if (header["ARCFILE"] != r["id"]+".fits" or header["PROV1"] != r["raw"]+".fits"
            or header["ORIGFILE"] != f"r.{r['raw']}_pst_0000.fits"):
        raise ValueError("The archive cube does not match the reduced product")

sof = {}
for block, path, category, role in re.findall(r"^\[([^]]+)\] SOF_CONTENT\s+(\S+)\s+(\w+)\s+(RAW|CALIB)\s*$",
                                              log,re.MULTILINE):
    sof.setdefault(block,[]).append(dict(original=path.rsplit("/",1)[-1],category=category,role=role))
combined = [r for block,entries in sof.items() if block.endswith("_tpl.rblog")
            for r in entries if r["category"]=="PIXTABLE_REDUCED"]
wanted = {f"r.{r['raw']}_pst_0002.fits" for r in exposures}
if {r["original"] for r in combined}!=wanted or len(combined)!=4:
    raise ValueError("Original pixel table identities differ")

def pixel_table(row):
    return "PIXTABLE" in " ".join(row[k].upper() for k in ("eso_origfile","eso_category","description"))

related_tables = [dict(queried=entry["id"],**row) for entry in link_sets for row in entry["exactRows"]
                  if pixel_table(row) or row["eso_origfile"] in wanted]
mapping=[]
for block, entries in sof.items():
    for row in entries:
        named = cals["archiveSuggested"].get(row["category"])
        if named and named["originalName"]==row["original"]:
            row["matchedFile"]=named["archiveName"]
            row["matchedSha256"]=named["sha256"]
    mapping.append(dict(block=block,inputs=entries))
missing_calibrations=sorted({(r["category"],r["original"]) for block in mapping for r in block["inputs"]
                             if r["role"]=="CALIB" and "matchedFile" not in r and
                             not r["category"].startswith("PIXTABLE") and not r["original"].startswith("r.")})
report=dict(schema="BKL046_30DOR_A826_ARCHIVE_PIXEL_TABLE_PROVENANCE_V1",
            recipeVersion="1.6.1",logSha256=log_pin,calibrationManifestSha256=cals_pin,
            rawManifestSha256=raw_pin,singleCubeManifestSha256=science_pin,
            parentSingleCubesInDataLink=sorted(set(exposure_lookup)&single_edges),
            parentDcArcHeaderBindingVerified=True, singleCubeFitsOriginalBindingVerified=True,
            parentPrimaryHeaderSha256=digest(main_header.tostring().encode("ascii")),
            originalInputTables=combined,
            originalCombinedProduct="PIXTABLE_COMBINED.fits" if "Created product PIXTABLE_COMBINED.fits" in log else None,
            recordedExposureWeightKind="EXPTIME" if "4 tables to be weighted using EXPTIME" in log else None,
            linkedPixelTables=related_tables,
            queriedDataLinks=link_sets,inputInventory=mapping,
            calibrationsWithoutVerifiedLocalNameMatch=missing_calibrations,
            historicalPixelWeightsVerified=False,scientificClosures=0,nativeExecutions=0)
with target.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
