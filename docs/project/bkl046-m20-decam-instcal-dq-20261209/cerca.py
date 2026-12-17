from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
from urllib.request import Request, urlopen

URL="https://astroarchive.noirlab.edu/api/adv_search/find/?limit=100"
CASES=(
    ("2013A-0351","2013-02-13T08:59:25","2013-02-13T09:00:25"),
    ("2014A-0327","2014-06-06T05:22:30","2014-06-06T05:24:30"),
    ("2014A-0327","2014-06-06T08:34:00","2014-06-06T08:36:00"),
)

def lookup(case):
    proposal, start, stop = case
    request=dict(outfields=["md5sum","archive_filename","original_filename","dateobs_center","proc_type","prod_type","ifilter","proposal"],
                 search=[["instrument","decam"],["proposal",proposal],["dateobs_center",start,stop]])
    r=Request(URL,data=json.dumps(request).encode(),headers={"Content-Type":"application/json"})
    with urlopen(r,timeout=25) as response:
        payload=json.loads(response.read(1024*1024))
    assert payload and "META" in payload[0]
    return dict(url=URL,request=request,metadata=payload[0],rows=payload[1:])

if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        result=list(pool.map(lookup,CASES))
    (Path(__file__).parent/"catalogo.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n", encoding="utf-8")
    print([[r["proc_type"]+":"+r["prod_type"] for r in x["rows"]] for x in result])
