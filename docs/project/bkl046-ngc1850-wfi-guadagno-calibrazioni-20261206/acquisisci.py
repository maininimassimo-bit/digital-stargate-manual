from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
import urllib.request

PAIRS = {
    "night25": {
        "bias": ["WFI.2002-09-24T20:32:07.534","WFI.2002-09-24T20:33:10.633"],
        "flatA": ["WFI.2002-09-24T20:53:13.294","WFI.2002-09-24T20:54:37.669"],
        "flatB": ["WFI.2002-09-24T21:08:16.777","WFI.2002-09-24T21:09:38.247"],
    },
    "night26": {
        "bias": ["WFI.2002-09-25T20:46:05.220","WFI.2002-09-25T20:47:21.922"],
        "flatA": ["WFI.2002-09-25T19:59:38.720","WFI.2002-09-25T20:01:09.773"],
        "flatB": ["WFI.2002-09-25T21:08:19.125","WFI.2002-09-25T21:09:43.131"],
    },
}


def download(ident, directory, headers):
    destination = directory / (ident.replace(":", "-") + ".raw")
    url = headers[ident]["archiveAccessUrl"]
    if not url.startswith("https://dataportal.eso.org/dataPortal/file/WFI."):
        raise ValueError(url)
    tmp = destination.with_suffix(".partial")
    with urllib.request.urlopen(url,timeout=60) as response:
        if response.status != 200:
            raise ValueError(ident)
        length = response.headers.get("Content-Length")
        digest = sha256()
        size = 0
        with tmp.open("xb") as file:
            for chunk in iter(lambda:response.read(1024*1024),b""):
                size += len(chunk)
                if size > 200*1024*1024:
                    raise ValueError("Unexpected size")
                file.write(chunk)
                digest.update(chunk)
    if size < 20*1024*1024 or (length is not None and size != int(length)):
        raise ValueError(f"{ident}: incomplete FITS response")
    with tmp.open("rb") as file:
        magic = file.read(8)
    if not (magic.startswith((b"\x1f\x9d", b"\x1f\x8b", b"SIMPLE"))):
        raise ValueError(f"{ident}: unexpected wire signature")
    tmp.rename(destination)
    print(ident,size,flush=True)
    return dict(id=ident,url=url,length=size,sha256=digest.hexdigest(),file=destination.name)


def main(root):
    headers = {r["id"]:r for r in json.loads((root/"riscontro-intestazioni.json").read_bytes())}
    ids = list(dict.fromkeys(i for night in PAIRS.values() for series in night.values() for i in series))
    assert len(ids)==12
    raw = root/"grezzi"
    raw.mkdir()
    with ThreadPoolExecutor(max_workers=3) as pool:
        result = list(pool.map(lambda ident:download(ident,raw,headers),ids))
    with (root/"manifest-grezzi.json").open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dict(pairs=PAIRS, files=result),indent=2)+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
