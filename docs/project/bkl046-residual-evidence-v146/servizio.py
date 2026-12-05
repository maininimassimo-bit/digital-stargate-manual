"""Read the current public catalog service at the three scoped epochs."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

folder=Path(sys.argv[1])
endpoint="https://gsss.stsci.edu/webservices/vo/CatalogSearch.aspx"
common=dict(RA="80.4827574992472",DEC="-69.49849235515426",SR="0.03312428816625865",
            FORMAT="CSV",CAT="GAIAeDR3",MINDET="5")


def query(pair):
    key,epoch=pair
    params=dict(common)
    if epoch:
        params["EPOCH"]=epoch
    url=endpoint+"?"+urlencode(params)
    status=None
    data=None
    try:
        with urlopen(url,timeout=25) as response:
            status=response.status
            data=response.read(10_000_001)
            assert len(data)<10_000_001
    except HTTPError as error:
        status=error.code
    except (TimeoutError,URLError):
        status="NETWORK_ERROR"
    result=dict(status=status,url=url,epoch=epoch)
    if data:
        name=key+".csv"
        with (folder/name).open("xb") as stream:
            stream.write(data)
        result.update(file=name,sha256=sha256(data).hexdigest(),bytes=len(data))
    return key,result


with ThreadPoolExecutor(max_workers=3) as pool:
    result=dict(pool.map(query,(("catalogo-default",None),("catalogo-2009","2009.534"),("catalogo-2026","2026.696"))))
with (folder/"test-servizio.json").open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(result,stream,sort_keys=True,indent=2)
    stream.write("\n")
print(json.dumps(result))
