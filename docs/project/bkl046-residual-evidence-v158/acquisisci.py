"""Download the calibrated and star-removed products of the nearest field."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
from subprocess import run
import sys
from urllib.parse import urlsplit

root=Path(sys.argv[1])
selection=(root/"selezione.json").read_bytes()
plan=json.loads(selection)
near=plan["candidates"][0]
assert near["field"]=="1816" and near["maxDistanceToSampleDegrees"]<1.4


def fetch(task):
    mode,url=task
    uri=urlsplit(url)
    assert uri.scheme=="https" and uri.hostname=="mdw.astro.columbia.edu"
    assert uri.path.startswith(("/downloads2/1816/","/downloads3/1816/"))
    target=root/("1816-"+mode.lower()+".fits")
    assert not target.exists()
    run(["curl.exe","--fail","--silent","--show-error","--max-time","90","--max-filesize",
         "150000000","--output",str(target),url],check=True)
    with target.open("rb") as stream:
        assert stream.read(9)==b"SIMPLE  ="
        stream.seek(0)
        digest=file_digest(stream,"sha256").hexdigest()
    assert target.stat().st_size % 2880 == 0
    return mode,dict(url=url,file=target.name,bytes=target.stat().st_size,sha256=digest)

with ThreadPoolExecutor(max_workers=2) as pool:
    receipt=dict(pool.map(fetch,near["urls"].items()))
result=dict(selectionSha256=sha256(selection).hexdigest(),sources=receipt)
with (root/"acquisizione.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump(result,f,sort_keys=True,indent=2)
    f.write("\n")
print(json.dumps(result))
