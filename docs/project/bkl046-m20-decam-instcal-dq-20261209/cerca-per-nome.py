from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from urllib.request import Request, urlopen

URL="https://astroarchive.noirlab.edu/api/adv_search/find/?limit=100"
CASES=("dec050439","140606_052442","140606_083605","130213_0900","177762")

def lookup(token):
    request=dict(outfields=["md5sum","archive_filename","original_filename","dateobs_center","proc_type","prod_type","ifilter","proposal"],
                 search=[["instrument","decam"],["archive_filename",token,"icontains"]])
    r=Request(URL,data=json.dumps(request).encode(),headers={"Content-Type":"application/json"})
    with urlopen(r,timeout=25) as response:
        payload=json.loads(response.read(1024*1024))
    assert payload and "META" in payload[0]
    return dict(token=token,url=URL,request=request,metadata=payload[0],rows=payload[1:])

if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        result=list(pool.map(lookup,CASES))
    (Path(__file__).parent/"catalogo-per-nome.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n", encoding="utf-8")
    print([(x["token"],[r["proc_type"]+":"+r["prod_type"] for r in x["rows"]]) for x in result])
