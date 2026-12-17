from hashlib import sha256
import json
from pathlib import Path
import re
import urllib.request


HERE=Path(__file__).resolve().parent
URL="https://archive.stsci.edu/pub/hlsp/deep47tuc/hlsp_deep47tuc_hst_acs_47tuc_f814w_v1_drz.fits"


def fetch(start,end,etag=None,total=None):
    target=URL+f"?dsg-range={start}-{end}"
    headers={"Range":f"bytes={start}-{end}","Accept-Encoding":"identity"}
    if etag:
        headers["If-Match"]=etag
    with urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=45) as response:
        observed=response.headers["ETag"]
        fields=re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",response.headers["Content-Range"] or "")
        if response.status!=206 or fields is None or tuple(map(int,fields.groups()[:2]))!=(start,end) or not observed:
            raise ValueError("Unexpected MAST byte range")
        length=int(fields.group(3))
        if (etag is not None and observed!=etag) or (total is not None and length!=total):
            raise ValueError("MAST object changed")
        raw=response.read(end-start+2)
    if len(raw)!=end-start+1:
        raise ValueError("MAST partial object incomplete")
    return raw,observed,length


def main():
    raw,etag,length=fetch(0,1151999)
    end=None
    for i in range(0,len(raw),80):
        if raw[i:i+8]==b"END     ":
            end=((i+80+2879)//2880)*2880
            break
    if end is None or not raw.startswith(b"SIMPLE  ="):
        raise ValueError("Primary FITS header not found")
    primary=raw[:end]
    with (HERE/"f814w-primary-header.fits").open("xb") as file:
        file.write(primary)
    result=dict(url=URL,etag=etag,objectBytes=length,headerBytes=end,headerSha256=sha256(primary).hexdigest())
    with (HERE/"acquisizione-header.json").open("x",encoding="utf-8") as file:
        json.dump(result,file,indent=2,sort_keys=True)
        file.write("\n")
    print(json.dumps(result))


if __name__=="__main__":
    main()
