from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen
root=Path(sys.argv[1])
service="https://archive.eso.org/tap_obs/sync"
coord={"61":(77.166199752330,-68.765091846470),"617":(77.168551866830,-68.765462845410)}
fields="obs_publisher_did,obs_collection,instrument_name,obs_id,dataproduct_type,em_min,em_max,t_min,s_region,s_ra,s_dec"
def acquire(entry):
    label,(ra,dec)=entry
    where=("dataproduct_type IN ('spectrum','cube') AND em_min<=6.584E-7 AND em_max>=6.548E-7"
           f" AND CONTAINS(POINT('ICRS',{ra:.12f},{dec:.12f}),s_region)=1")
    adql=f"SELECT TOP 1000 {fields} FROM ivoa.ObsCore WHERE {where} ORDER BY obs_publisher_did"
    params=urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="csv",MAXREC="1000",QUERY=adql))
    try:
        with urlopen(service+"?"+params,timeout=45) as response:
            payload=response.read(12_000_001)
            status=response.status
        if status!=200 or not payload or len(payload)>12_000_000:
            raise ValueError(f"{label}: invalid bounded response ({status}, {len(payload)} bytes)")
        rows=csv.DictReader(StringIO(payload.decode("utf-8-sig")))
        if rows.fieldnames is None or not set(fields.split(","))<=set(rows.fieldnames):
            raise ValueError("Missing ESO fields")
        records=list(rows)
        if len(records)>=1000:
            raise ValueError("Truncated ESO response")
        with (root/("eso-halfa-"+label+".csv")).open("xb") as file:
            file.write(payload)
        return label,{"endpoint":service,"adql":adql,"httpStatus":status,"rowCount":len(records),
                      "bytes":len(payload),"sha256":sha256(payload).hexdigest(),
                      "instruments":sorted({row["instrument_name"] for row in records})}
    except Exception as error:
        return label,{"endpoint":service,"adql":adql,"errorType":type(error).__name__,
                      "error":str(error),"httpStatus":getattr(error,"code",None)}
with ThreadPoolExecutor(max_workers=2) as executor:
    manifest=dict(executor.map(acquire,coord.items()))
with (root/"eso-halfa-acquisizione.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(manifest,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps({key:(item.get("httpStatus"),item.get("rowCount"),item.get("instruments")) for key,item in manifest.items()}))
