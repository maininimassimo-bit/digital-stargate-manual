from hashlib import sha256
import json
from pathlib import Path
import sys
import urllib.request

source,folder=map(Path,sys.argv[1:])
raw=source.read_bytes()
source_sha="f079421e7dabf0dfcbaf2473d0e405902b5cf02113c584b2446d3dfc9e3a9ca6"
if sha256(raw).hexdigest()!=source_sha:
    raise ValueError("Frozen MAST receipt differs")
roots=["j8mf01esq","j8mf01euq","j8oc01svq","j8oc01sxq"]
metadata={m["root"]:m for m in json.loads(raw)["members"]}
rows=[]
for root in roots:
    m=metadata[root]
    url=m["archiveUrl"]
    etag=m["objectEtag"]
    file=root+"_flc.fits"
    digest=sha256()
    req=urllib.request.Request(url,headers={"If-Match":etag,"Accept-Encoding":"identity"})
    with urllib.request.urlopen(req,timeout=60) as response,(folder/(file+".part")).open("xb") as out:
        if response.status!=200 or response.headers.get("ETag")!=etag or int(response.headers["Content-Length"])!=m["dataBytes"]:
            raise ValueError("Published archive identity changed")
        prefix=response.read(65536)
        if sha256(prefix).hexdigest()!=m["prefixSha256"]:
            raise ValueError("Published FITS prefix changed")
        out.write(prefix)
        digest.update(prefix)
        length=len(prefix)
        while chunk:=response.read(1<<20):
            out.write(chunk)
            digest.update(chunk)
            length+=len(chunk)
    if length!=m["dataBytes"]:
        raise ValueError("Truncated exposure")
    (folder/(file+".part")).rename(folder/file)
    rows.append(dict(file=file,sha256=digest.hexdigest(),bytes=length,root=root,
                     url=url,etag=etag,expTime=m["f658nExposureSeconds"],group=m["association"]))
    print(root,digest.hexdigest(),flush=True)
with (folder/"ingressi.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(dict(headerReceiptSha256=source_sha,files=rows),out,indent=2)
    out.write("\n")

