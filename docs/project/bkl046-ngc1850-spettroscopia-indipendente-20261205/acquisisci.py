import concurrent.futures
from hashlib import sha256
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request
from urllib.error import URLError,HTTPError

root=Path(sys.argv[1])
v="https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?"
v2="https://vizier.cds.unistra.fr/viz-bin/asu-tsv?"
def query(base,pairs):
    return base+urllib.parse.urlencode(pairs)
assoc={"-source":"B/assocdata/obscore","-c":"77.168554053 -68.765457977","-c.rs":"2","-out.max":"200","-out.all":"1"}
m2fs={"-source":"J/MNRAS/504/4160/table5","-c":"77.168554053 -68.765457977","-c.rs":"60","-out.max":"200","-out.all":"1"}
sites={
    "cds-617.fits":"https://cdsarc.cds.unistra.fr/ftp/J/MNRAS/518/1505/fits/ngc1850id000000617.fits",
    "obs-core-harvard.tsv":query(v,assoc),
    "obs-core-cds.tsv":query(v2,assoc),
    "m2fs-harvard.tsv":query(v,m2fs),
    "m2fs-cds.tsv":query(v2,m2fs),
    "waggs-ljmu.html":"https://www.astro.ljmu.ac.uk/~astcushe/waggs/data.html",
    "waggs-aao.html":"https://www.aao.gov.au/surveys/waggs",
}
def fetch(item):
    name,url=item
    try:
        try:
            response=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"DSG-research/1.0"}),timeout=15)
        except HTTPError as err:
            response=err
        with response as f:
            data=f.read(4*1024**2+1)
            if len(data)>4*1024**2:
                raise ValueError("Unexpected response size")
            (root/name).write_bytes(data)
            return name,dict(url=url,finalUrl=f.geturl(),status=f.status,mediaType=f.headers.get_content_type(),
                             bytes=len(data),sha256=sha256(data).hexdigest(),
                             fits=data.startswith(b"SIMPLE  ="))
    except (OSError,URLError,ValueError) as err:
        return name,dict(url=url,error=str(err))
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    result=dict(pool.map(fetch,sites.items()))
(root/"accessi.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")
for k,v in sorted(result.items()):
    print(k,v.get("status",v.get("error")),v.get("bytes"),v.get("fits"))
