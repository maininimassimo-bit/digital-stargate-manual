from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request

catalogue, output = map(Path, sys.argv[1:])
raw = catalogue.read_bytes()
pin = "28bc27d2ebcee2b8c3bfe76b95f75f27a11c813f8496c2557c9e4e632f3b1266"
assert sha256(raw).hexdigest() == pin
names = {f"{visit}_{suffix}.fits"
         for visit in ("ifiv01040", "ifiv02020") for suffix in ("asn", "trl")}
rows = {r["filename"]: r for r in json.loads(raw)["products"]
        if r["filename"] in names and r["access"] == "PUBLIC"}
assert set(rows) == names


def download(name):
    row = rows[name]
    visit = name.split("_")[0]
    url = f"https://stpubdata.s3.amazonaws.com/hst/public/ifiv/{visit}/{name}"
    try:
        stream = urllib.request.urlopen(url, timeout=20)
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        url = ("https://mast.stsci.edu/api/v0.1/Download/file?"
               + urllib.parse.urlencode(dict(uri=row["jdaviz_uri"])))
        stream = urllib.request.urlopen(url, timeout=20)
    limit = row["size"] + 65536
    with stream:
        data = stream.read(limit + 1)
    assert 0 < len(data) <= limit and len(data) % 2880 == 0 and data.startswith(b"SIMPLE  ")
    path = output / name
    with path.open("xb") as file:
        file.write(data)
    assert path.read_bytes() == data
    return dict(filename=name, url=url, size=len(data), catalogueSize=row["size"],
                sha256=sha256(data).hexdigest())


with ThreadPoolExecutor(max_workers=4) as pool:
    records = list(pool.map(download, sorted(names)))
with (output / "associazioni-ingressi.json").open("x", encoding="utf-8", newline="\n") as file:
    print(json.dumps(dict(catalogueSha256=pin, files=records), indent=2, sort_keys=True), file=file)
print(f"Verified files: {len(records)}")
