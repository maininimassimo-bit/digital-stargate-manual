"""Acquire full detector products only where both FITS prefixes were accessible."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import URLError

root=Path(__file__).parent
probes=(root/"sonda-quadranti.json").read_bytes()
report=json.loads(probes)
by_ref={}
for item in report["probes"]:
    by_ref.setdefault(item["ref"],[]).append(item)
wanted={ref:items for ref,items in by_ref.items() if {a["kind"] for a in items}=={"sciimg","mskimg"}
        and all(a["fitsPrefixRead"] for a in items)}
folder=root/"quadranti-range"
folder.mkdir()

def get(item):
    visit,kind=item["ref"],item["kind"]
    last=item["attempts"][-1]
    name=f"ztf_{visit}_000282_zr_c11_o_q2_{kind}.fits"
    req=Request(last["url"],headers={"User-Agent":"DigitalStarGate-archive-research/1.0","Range":"bytes=0-2879"})
    try:
        with urlopen(req,timeout=25) as response:
            data=response.read(55_000_001)
        if len(data)>55_000_000 or len(data)<200000 or len(data)%2880 or (
                sha256(data[:2880]).hexdigest()!=last["firstBlockSha256"]):
            raise ValueError("Full detector product fails the size or prefix check")
        return {"ref":visit,"kind":kind,"file":name,"url":last["url"],"sha256":sha256(data).hexdigest(),
                "sizeBytes":len(data)},data
    except (URLError,TimeoutError,ValueError,OSError) as exc:
        return {"ref":visit,"kind":kind,"unavailable":True,"error":str(exc)},None

records=[]
with ThreadPoolExecutor(max_workers=2) as pool:
    for ref,items in sorted(wanted.items()):
        results=list(pool.map(get,items))
        complete=all(data is not None for _,data in results)
        if complete:
            for entry,data in results:
                with (folder/entry["file"]).open("xb") as file:
                    file.write(data)
        records.append({"ref":ref,"complete":complete,"products":[entry for entry,_ in results]})
with (root/"quadranti-range.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump({"probeSha256":sha256(probes).hexdigest(),"visits":records},out,sort_keys=True,indent=2)
    out.write("\n")
print("FULL_VISITS",sum(row["complete"] for row in records))