from concurrent.futures import ThreadPoolExecutor
import csv
import io
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen
root=Path(sys.argv[1])
common="SELECT TOP 250 dp_id,obs_id,target_name,instrument_name,s_ra,s_dec,s_fov,s_region,t_min,t_max,t_exptime,em_min,em_max,access_estsize,access_url FROM ivoa.ObsCore WHERE instrument_name='MUSE' AND dataproduct_type='cube' AND em_min<6.545E-7 AND em_max>6.600E-7 AND "
jobs={
    "rettangolo":common+"s_ra BETWEEN 84.44 AND 84.85 AND s_dec BETWEEN -69.18 AND -69.03 ORDER BY t_min,dp_id",
    "cerchio":common+"INTERSECTS(CIRCLE('ICRS',84.64284925734249,-69.10196717518609,0.008),s_region)=1 ORDER BY t_min,dp_id",
    "programma":common+"proposal_id='60.A-9351(A)' ORDER BY t_min,dp_id",
}
def query(item):
    key,adql=item
    (root/(key+".adql")).write_text(adql+"\n",encoding="utf-8")
    params=urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="csv",MAXREC=251,QUERY=adql))
    try:
        with urlopen("https://archive.eso.org/tap_obs/sync?"+params,timeout=22) as response:
            payload=response.read(3*1024*1024)
        if not payload.startswith(b"dp_id,"):
            raise ValueError(f"{key}: not an ObsCore CSV: {payload[:170]!r}")
        rows=list(csv.DictReader(io.StringIO(payload.decode())))
        if len(rows)>=250:
            raise ValueError("Query reached the 250-row limit")
        (root/(key+".csv")).write_bytes(payload)
        return key,len(rows),[(r["dp_id"],r["s_ra"],r["s_dec"]) for r in rows]
    except (OSError,ValueError) as error:
        return key,type(error).__name__,str(error)
with ThreadPoolExecutor(max_workers=3) as pool:
    records=list(pool.map(query,jobs.items()))
(root/"esiti.json").write_text(json.dumps(records,indent=2)+"\n",encoding="utf-8")
for record in records:
    print(record)
