from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import urllib.request


HERE=Path(__file__).resolve().parent
BASE="https://archive.stsci.edu/pub/hlsp/deep47tuc/ArtificialStarTests/"
OBJECTS={"mainseq":"MainSequence/hlsp_deep47tuc_hst_acs_47tuc-sim-mainseq_f606w-f814w_v1_catalog.txt",
         "wdcs":"WDCS/hlsp_deep47tuc_hst_acs_47tuc-sim-wdcs_f606w-f814w_v1_catalog.txt"}


def fetch(row):
    name,suffix=row
    url=BASE+suffix
    target=HERE/(name+".txt")
    request=urllib.request.Request(url,headers={"Accept-Encoding":"identity"})
    with tempfile.NamedTemporaryFile(prefix=".catalog-",dir=HERE,delete=False) as file:
        staging=Path(file.name)
        try:
            with urllib.request.urlopen(request,timeout=45) as reply:
                if reply.status!=200 or reply.geturl()!=url:
                    raise ValueError(f"{name}: unexpected transfer")
                size=int(reply.headers["Content-Length"])
                if not 1_000_000 < size < 150_000_000:
                    raise ValueError(f"{name}: unexpected length")
                etag=reply.headers["ETag"]
                pin=sha256()
                count=0
                while part:=reply.read(1024*1024):
                    file.write(part)
                    pin.update(part)
                    count+=len(part)
            if count!=size:
                raise ValueError(f"{name}: incomplete download")
            file.flush()
            file.close()
            staging.rename(target)
        finally:
            staging.unlink(missing_ok=True)
    return dict(name=name,url=url,bytes=count,etag=etag,sha256=pin.hexdigest())


if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=2) as pool:
        entries=list(pool.map(fetch,OBJECTS.items()))
    with (HERE/"acquisizione.json").open("x",encoding="utf-8") as file:
        json.dump(entries,file,sort_keys=True,indent=2)
        file.write("\n")
    print(json.dumps(entries))
