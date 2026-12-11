"""Retry only missing PSF objects in the frozen independent cohort."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
import urllib.request
from urllib.error import URLError

root = Path(__file__).parent
manifest = (root/"acquisizione.json").read_bytes()
assert sha256(manifest).hexdigest() == "ea7cd2571e83dd89ffeE6d2148b58088463a0e851aed3353f7cc09d4a0eb57e2".lower()
missing = [entry for entry in json.loads(manifest)["psfProducts"] if entry.get("unavailable")]


def retry(entry):
    url = entry["attempts"][0]["url"]
    variants = [url+"?gzip=false", url+"?download=true",
                url.replace("irsa.ipac.caltech.edu","irsawebops2.ipac.caltech.edu")]
    errors = []
    for address in variants:
        try:
            request = urllib.request.Request(address,headers={"User-Agent":"DigitalStarGate-archive-research/1.0"})
            with urllib.request.urlopen(request,timeout=12) as result:
                data = result.read(65537)
            if not data.startswith(b"SIMPLE  =") or len(data)%2880 or len(data)>65536:
                raise ValueError("Invalid FITS stream")
        except (URLError, TimeoutError, ValueError) as error:
            errors.append({"url":address,"error":str(error)})
            continue
        with (root/"psf"/entry["file"]).open("xb") as file:
            file.write(data)
        return {"ref":entry["ref"],"file":entry["file"],"url":address,"sha256":sha256(data).hexdigest(),
                "attempts":errors}
    return {"ref":entry["ref"],"unavailable":True,"attempts":errors}


with ThreadPoolExecutor(max_workers=4) as pool:
    entries = list(pool.map(retry,missing))
with (root/"recupero.json").open("x",encoding="utf-8",newline="\n") as file:
    json.dump(entries,file,indent=2,sort_keys=True)
    file.write("\n")
print("RECOVERED",sum(not entry.get("unavailable") for entry in entries))