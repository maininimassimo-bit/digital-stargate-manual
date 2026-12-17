"""Save public MAST product listings and FITS trailer for the two reference exposures."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

root=Path(sys.argv[1])
exps=("iabj02a6q","ifk901urq")


def save(name,data):
    with (root/name).open("xb") as f:
        f.write(data)
    return dict(file=name,sha256=sha256(data).hexdigest(),bytes=len(data))


def download(url, timeout, limit):
    try:
        with urlopen(url,timeout=timeout) as r:
            content=r.read(limit+1)
            assert len(content)<=limit
            return r.status,content
    except HTTPError as exc:
        return exc.code,None
    except (TimeoutError, URLError):
        return "NETWORK_ERROR",None


def mast(service, params):
    spec=dict(service=service,params=params,format="json",pagesize=500,page=1)
    return "https://mast.stsci.edu/api/v0/invoke?"+urlencode({"request":json.dumps(spec)})


def trailer(exp):
    options={}
    for suffix in ("_trl.fits","_trl"):
        name=exp+suffix
        url="https://mast.stsci.edu/api/v0.1/Download/file?"+urlencode({"uri":"mast:HST/product/"+name})
        status,raw=download(url,20,12_000_000)
        options[name]=dict(status=status,url=url)
        if status==200:
            options[name].update(save(name,raw))
    return options


def products(exp):
    query=mast("Mast.Caom.Filtered",dict(columns="obsid,obs_id,proposal_id,dataRights",
               filters=[dict(paramName="obs_id",values=[exp]),dict(paramName="obs_collection",values=["HST"])]))
    status,raw=download(query,20,2_000_000)
    info=dict(status=status,url=query)
    if status==200:
        info.update(save(exp+"-observations.json",raw))
        data=json.loads(raw).get("data",[])
        ids=sorted({str(r["obsid"]) for r in data if r["obs_id"]==exp})
        info["records"]=len(data)
        if ids:
            url=mast("Mast.Caom.Products",dict(obsid=",".join(ids)))
            product_status,table=download(url,20,12_000_000)
            info["products"]=dict(status=product_status,url=url)
            if product_status==200:
                info["products"].update(save(exp+"-products.json",table))
    return info


requests=[(kind,exp,work) for kind,work in (("trailers",trailer),("metadata",products)) for exp in exps]
receipt={}
with ThreadPoolExecutor(max_workers=4) as pool:
    futures={(kind,exp):pool.submit(work,exp) for kind,exp,work in requests}
    for (kind,exp),future in futures.items():
        receipt.setdefault(exp,{})[kind]=future.result()
data=(json.dumps(receipt,indent=2,sort_keys=True)+"\n").encode()
save("acquisition.json",data)
print(data.decode())
