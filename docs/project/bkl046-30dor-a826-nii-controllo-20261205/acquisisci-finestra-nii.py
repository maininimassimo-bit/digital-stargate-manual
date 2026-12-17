"""Retrieve complete-field ESO spectral windows for the three 30 Dor A cubes."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

directory=Path(sys.argv[1])
products={"A785":"ADP.2016-07-14T14:17:17.785","A818":"ADP.2016-07-14T14:17:17.818",
          "A826":"ADP.2016-07-14T14:17:17.826"}
rows=[]
for label,arc in products.items():
    band="6.545e-7 6.600e-7"
    url="https://dataportal.eso.org/dataPortal/soda/sync?"+urlencode({"ID":"ivo://eso.org/ID?"+arc,"BAND":band})
    path=directory/(label+"-6545-6600.fits")
    if path.exists():
        raise FileExistsError(path)
    with tempfile.TemporaryDirectory(prefix="soda-",dir=directory) as tmp:
        pending=Path(tmp)/path.name
        digest=sha256()
        size=0
        with urlopen(url,timeout=50) as remote,pending.open("xb") as local:
            content=remote.read(1024**2)
            if not content.startswith(b"SIMPLE  ="):
                raise ValueError(f"{label}: expected FITS response")
            while content:
                size+=len(content)
                if size>60_000_000:
                    raise ValueError(f"{label}: exceeded response envelope")
                digest.update(content)
                local.write(content)
                content=remote.read(1024**2)
        if size%2880:
            raise ValueError(f"{label}: incomplete FITS framing")
        pending.rename(path)
    rows.append({"label":label,"archiveId":arc,"name":path.name,"bytes":size,"sha256":digest.hexdigest(),"url":url})
    print(json.dumps(rows[-1]),flush=True)
with (directory/"acquisizione.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(rows,out,sort_keys=True,indent=2)
    out.write("\n")