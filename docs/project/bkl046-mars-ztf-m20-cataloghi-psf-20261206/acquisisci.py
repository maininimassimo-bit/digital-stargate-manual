"""Acquire the pipeline PSF catalog for each of the four fixed M20 exposures."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request,urlopen

from astropy.io.fits import open as fits_open

PIN="0c0a8fab0a56832bf4b4c2038607cf7d46686811216e9165c946957af2999a41"

def fetch(folder,row):
    base=row["responseURL"].split("?")[0].removesuffix("_sciimg.fits")
    leaf=base.split("/")[-1]+"_psfcat.fits"
    url=base+"_psfcat.fits"
    target=folder/leaf
    errors=[]
    for attempt in range(6):
        address=url+("?" if attempt%2 else "")
        headers={"Accept-Encoding":"identity"}
        if attempt in (2,3):
            headers["Range"]="bytes=0-2879"
        try:
            with urlopen(Request(address,headers=headers),timeout=30) as reply:
                assert urlsplit(reply.geturl()).hostname=="irsa.ipac.caltech.edu"
                raw=reply.read(24*1024**2+1)
            assert len(raw) <= 24*1024**2
            if len(raw)<=2880:
                continue
            with fits_open(BytesIO(raw),memmap=False) as hdus:
                tables=[h for h in hdus if getattr(h,"columns",None) is not None and h.data is not None]
                assert tables,leaf
                info=[dict(rows=len(t.data),columns=t.columns.names) for t in tables]
            identity={"file":leaf,"exposure":row["referenceId"],"sha256":sha256(raw).hexdigest(),
                      "bytes":len(raw),"url":address,"tables":info}
            with target.open("xb") as f:
                f.write(raw)
            print("VERIFIED",leaf,len(raw),flush=True)
            return identity
        except HTTPError as exc:
            if exc.code not in (429,500,502,503,504):
                raise
            errors.append(exc.code)
        except TimeoutError:
            errors.append("timeout")
        time.sleep(min(2**attempt,6))
    return dict(file=leaf,exposure=row["referenceId"],errors=errors)


def main(root,folder,output):
    raw=(root/"BKL046-MARS-ZTF-M20-copertura-1800-20261206"/"acquisizioni-v2.json").read_bytes()
    assert sha256(raw).hexdigest()==PIN
    items=[r for r in json.loads(raw)["inputs"] if r["role"]=="science"]
    assert len(items)==4
    with ThreadPoolExecutor(2) as pool:
        result=list(pool.map(lambda row:fetch(folder,row),items))
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL046_M20_ZTF_PSF_CATALOGS_DOWNLOAD_V1","exposuresSha256":PIN,"inputs":result},f,indent=2)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
