import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.etree import ElementTree as ET
sys.path.insert(0,sys.argv[2])
from astropy.io import fits

POS = {418: "181.36450766713503,30.102226978621747", 612: "180.80881976105175,30.1305369388071"}
SIAP = "https://archive.cefca.es/catalogues/vo/siap/jplus-dr4/reduced"
root = Path(sys.argv[1])
root.mkdir(parents=True, exist_ok=True)

def query(source, position):
    raw = urllib.request.urlopen(SIAP + "?" + urllib.parse.urlencode(
        {"POS": position, "SIZE": "0.01", "FORMAT": "image/fits"}), timeout=30).read(2**20)
    (root / f"siap-{source}.xml").write_bytes(raw)
    tree = ET.fromstring(raw)
    status = [e.get("value") for e in tree.findall(".//{*}INFO") if e.get("name") == "QUERY_STATUS"]
    if status != ["OK"]:
        raise ValueError(status)
    table = tree.find(".//{*}TABLE")
    columns = [e.get("name") for e in table.findall("{*}FIELD")]
    entries = {}
    for row in table.findall(".//{*}TR"):
        data = dict(zip(columns, [e.text for e in row], strict=True))
        if data["BandPass"] in {"J0378", "J0395"}:
            match = re.fullmatch(re.escape(SIAP) + r"/get_fits\?id=(\d+)", data["Url"])
            if not match:
                raise ValueError(data["Url"])
            entries[match[1]] = {"id": match[1], "name": data["Name"], "band": data["BandPass"],
                                  "mjd": data["Image_MJDateObs"], "url": data["Url"],
                                  "expectedBytes": int(data["Image_FileSize"])}
    return entries

by_source = {source: query(source, position) for source, position in POS.items()}

def acquire(row):
    filename = root / (row["id"] + ".fits")
    target = filename.with_suffix(".partial")
    expected = row["expectedBytes"]
    if not target.exists():
        n = 0
        with urllib.request.urlopen(row["url"], timeout=45) as src, open(target, "xb") as out:
            for block in iter(lambda: src.read(1024 * 1024), b""):
                n += len(block)
                if n > 160 * 1024 * 1024:
                    raise ValueError("Body exceeded download limit")
                out.write(block)
    with target.open("rb") as stream:
        n = target.stat().st_size
        sha = hashlib.file_digest(stream, "sha256")
        with fits.open(target, disable_image_compression=True) as hdus:
            names = ["PRIMARY", "IMAGE", "MASKED_PIXELS", "BACKGROUND_MODEL", "MASK_MODEL"]
            if list(h.name for h in hdus) != names:
                raise ValueError("Incomplete or unexpected FITS")
            end = hdus[-1].fileinfo()
            if end["datLoc"] + end["datSpan"] != n:
                raise ValueError("FITS size differs from exact HDU extent")
            for hdu in hdus:
                if hdu.verify_checksum() != 1 or hdu.verify_datasum() != 1:
                    raise ValueError((filename, hdu.name, "FITS integrity failed"))
            expected_utc = row["name"].split("-")[1]
            observed_utc = hdus["IMAGE"].header["DATE-OBS"][:19].replace("-", "").replace(":", "")
            if expected_utc != observed_utc or hdus["IMAGE"].header["FILTER"] != row["band"]:
                raise ValueError("FITS provenance mismatch")
    target.rename(filename)
    return {**row, "sha256": sha.hexdigest(), "filename": filename.name, "actualBytes": n, "verifiedHdus": names}

common = set(by_source[418]) & set(by_source[612])
with ThreadPoolExecutor(max_workers=3) as executor:
    measurements = list(executor.map(acquire, [by_source[418][i] for i in sorted(common)]))
print(json.dumps({"positions": POS, "selectedPerSource": by_source, "files": measurements}, indent=2))
