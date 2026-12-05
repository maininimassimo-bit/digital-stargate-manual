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
names = {f"{exposure}_{stage}.fits"
         for exposure in ("ifiv01lmq", "ifiv01lqq", "ifiv02iiq") for stage in ("flt",)}
rows = {r["filename"]: r for r in json.loads(raw)["products"]
        if r["filename"] in names and r["access"] == "PUBLIC"}
assert set(rows) == names


def download(name):
    row = rows[name]
    expected = row["size"]
    key = name.split("_")[0]
    url = f"https://stpubdata.s3.amazonaws.com/hst/public/ifiv/{key}/{name}"
    try:
        stream = urllib.request.urlopen(url, timeout=30)
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        url = ("https://mast.stsci.edu/api/v0.1/Download/file?"
               + urllib.parse.urlencode(dict(uri=row["jdaviz_uri"])))
        stream = urllib.request.urlopen(url, timeout=30)
    staging = output / (name + ".partial")
    final = output / name
    assert not final.exists()
    hasher = sha256()
    size = 0
    with stream, staging.open("xb") as file:
        while chunk := stream.read(1024 * 1024):
            if size == 0:
                assert chunk.startswith(b"SIMPLE  ")
            size += len(chunk)
            assert size <= expected
            hasher.update(chunk)
            file.write(chunk)
    assert size == expected
    staging.rename(final)
    with final.open("rb") as file:
        assert sha256_file(file) == hasher.hexdigest()
    return dict(filename=name, url=url, size=size, sha256=hasher.hexdigest())


def sha256_file(file):
    digest = sha256()
    while chunk := file.read(1024 * 1024):
        digest.update(chunk)
    return digest.hexdigest()


with ThreadPoolExecutor(max_workers=2) as pool:
    records = list(pool.map(download, sorted(names)))
with (output / "ingressi.json").open("x", encoding="utf-8", newline="\n") as file:
    print(json.dumps(dict(catalogueSha256=pin, files=records), indent=2, sort_keys=True), file=file)
print(f"Verified files: {len(records)}")
