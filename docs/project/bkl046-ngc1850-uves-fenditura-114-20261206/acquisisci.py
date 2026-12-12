"""Read the public ESO headers for the closest slit-mode programme."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request

PIN="92d2e047dee30517b05f34c86b8ad2a420a031f98fa4a0d7f98e354631633a55"


def fetch(out, identifier):
    if not re.fullmatch(r"UVES\.\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}",identifier):
        raise ValueError(identifier)
    url="https://archive.eso.org/hdr?DpId="+identifier
    try:
        with urllib.request.urlopen(url,timeout=22) as response:
            payload=response.read(500_001)
        if len(payload)>500_000 or identifier.encode() not in payload or b"EXPTIME" not in payload:
            return dict(id=identifier,status="incomplete_header")
    except urllib.error.HTTPError as error:
        return dict(id=identifier,status=error.code)
    except (TimeoutError,urllib.error.URLError) as error:
        return dict(id=identifier,status=type(error).__name__)
    path=out/(identifier.replace(":","-")+".html")
    with path.open("xb") as file:
        file.write(payload)
    return dict(id=identifier,status=200,file=path.name,length=len(payload),sha256=sha256(payload).hexdigest())


def main(source,output):
    raw=source.read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("ESO snapshot differs")
    rows=list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
    ids=sorted({r["dp_id"] for r in rows if r["instrument"]=="UVES" and r["dp_tech"]=="ECHELLE"
                and r["prog_id"]=="114.272M.001"})
    assert len(ids)==16
    out=output/"headers"
    out.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        report=list(pool.map(lambda i:fetch(out,i),ids))
    with (output/"manifest.json").open("x",encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(report,indent=2)+"\n")
    print(json.dumps({status:sum(r["status"]==status for r in report) for status in dict.fromkeys(r["status"] for r in report)}))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
