from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

base=Path(__file__).resolve().parent
endpoint="https://archive.stsci.edu/hst/search.php"
fields="sci_data_set_name,sci_targname,sci_ra,sci_dec,sci_instrume,sci_spec_1234,sci_pep_id,sci_actual_duration"
targets={
 "NGC2808": (138.0,-64.85), "M4": (245.90,-26.53), "NGC104": (6.02,-72.08),
 "NGC5139": (201.70,-47.48), "NGC6397": (265.18,-53.67), "NGC6752": (287.72,-59.98),
 "NGC6341": (259.28,43.14), "NGC288": (13.19,-26.58), "NGC6791": (290.22,37.77),
 "NGC6656": (279.10,-23.90), "NGC6121":(245.90,-26.53), "NGC6681": (280.80,-32.29),
}
targets.pop("NGC6121")

def inspect(args):
    target, (ra,dec) = args
    query=endpoint+"?"+urlencode(dict(RA=ra,DEC=dec,radius=15,sci_spec_1234="F814W",
        sci_instrume="WFC3",max_records=5000,selectedColumnsCsv=fields,outputformat="CSV",action="Search"))
    with urlopen(query,timeout=25) as r:
        data=r.read()
    decoded=data.decode("utf-8-sig")
    rows=list(csv.DictReader(StringIO(decoded)))
    keys=("Dataset","Instrument","Filters/Gratings","Proposal ID","Exp Time")
    assert not rows or all(k in rows[0] for k in keys),target
    assert len(rows)<5000 and (not rows or rows[0]["Dataset"]=="string")
    groups={}
    for row in rows[1:]:
        assert row["Instrument"].strip()=="WFC3" and row["Filters/Gratings"]=="F814W", row
        p=int(row["Proposal ID"])
        groups.setdefault(p,[]).append([row["Dataset"],float(row["Exp Time"]),row["Target Name"]])
    with (base/f"mast-{target}.csv").open("xb") as f:
        f.write(data)
    return target, dict(url=query,sha256=sha256(data).hexdigest(),groups=groups)

with ThreadPoolExecutor(5) as pool:
    screen=dict(pool.map(inspect,targets.items()))
with (base/"censimento-posizioni.json").open("x",encoding="utf-8") as f:
    json.dump(screen,f,sort_keys=True,indent=2)
    f.write("\n")
for t,r in screen.items():
    print(t,{p:[len(q), min(x[1] for x in q), max(x[1] for x in q)] for p,q in r["groups"].items()})

