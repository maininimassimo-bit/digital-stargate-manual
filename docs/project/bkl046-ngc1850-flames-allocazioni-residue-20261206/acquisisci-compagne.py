"""Retrieve only public raw GIRAFFE companions missing an OzPoz readback."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request

PAIR_HASH="10402bd2a70217a62116c7f7c3d0527166822b69ec12f0cc937bb6ac924bfb9e"


def fetch(out, identifier):
    if not re.fullmatch(r"GIRAF\.\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}",identifier):
        raise ValueError(identifier)
    url="https://dataportal.eso.org/dataPortal/file/"+identifier
    path=out/(identifier.replace(":","-")+".fits")
    temporary=path.with_suffix(".partial")
    try:
        request=urllib.request.Request(url,headers={"User-Agent":"DigitalStarGate-archive-replay"})
        with urllib.request.urlopen(request,timeout=32) as response, temporary.open("xb") as file:
            declared=response.headers.get("Content-Length")
            digest=sha256()
            size=0
            for block in iter(lambda:response.read(1_048_576),b""):
                size+=len(block)
                if size>80_000_000:
                    raise ValueError("Unexpected archive length")
                digest.update(block)
                file.write(block)
        with temporary.open("rb") as source:
            magic=source.read(8)
        if not magic.startswith((b"\x1f\x9d",b"\x1f\x8b",b"SIMPLE")) or not size or (
                declared is not None and size!=int(declared)):
            raise ValueError("Incomplete or unexpected archive payload")
        temporary.rename(path)
        row=dict(id=identifier,status=200,file=path.name,length=size,sha256=digest.hexdigest())
    except urllib.error.HTTPError as error:
        row=dict(id=identifier,status=error.code)
    except (TimeoutError,urllib.error.URLError,ValueError,OSError) as error:
        row=dict(id=identifier,status=type(error).__name__)
    print(json.dumps(row),flush=True)
    return row


def main(source,output):
    raw=source.read_bytes()
    if sha256(raw).hexdigest()!=PAIR_HASH:
        raise ValueError("Historical association file differs")
    rows=json.loads(raw)["pairs"]
    pending=[r["giraffeArchiveId"] for r in rows if r["companionAllocation"] is None]
    assert len(rows)==21 and len(set(pending))==len(pending)==17
    out=output/"originali"
    out.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(lambda i:fetch(out,i),pending))
    report=dict(schema="BKL046_GIRAFFE_COMPANION_RETRIEVAL_V1",pairReportSha256=PAIR_HASH,results=results)
    with (output/"acquisizioni.json").open("x",encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
