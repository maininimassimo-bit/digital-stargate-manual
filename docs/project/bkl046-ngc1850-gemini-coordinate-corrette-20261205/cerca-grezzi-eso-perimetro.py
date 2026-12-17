"""Search ESO raw public optical spectroscopy independently of Phase 3 coverage."""
import csv
import hashlib
from io import StringIO
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

root=Path(sys.argv[1])
service="https://archive.eso.org/tap_obs/sync"
coordinate="(ra BETWEEN 76.89 AND 77.45 AND dec BETWEEN -68.866 AND -68.665)"
pointing="(ra_pnt BETWEEN 76.89 AND 77.45 AND dec_pnt BETWEEN -68.866 AND -68.665)"
fields="instrument,dp_tech,COUNT(*) AS n"
base="dp_cat='SCIENCE' AND (instrument IN ('FLAMES','GIRAFFE','UVES','XSHOOTER','FORS1','FORS2','EFOSC','HARPS','ESPRESSO','VIMOS','MUSE') OR dp_tech LIKE '%SPEC%')"
queries={
    "eso-grezzi-box-raggruppati":f"SELECT {fields} FROM dbo.raw WHERE {base} AND ({coordinate} OR {pointing}) GROUP BY instrument,dp_tech",
    "eso-grezzi-box-dettagli":f"""SELECT TOP 900 dp_id,instrument,dp_tech,dp_type,target,prog_id,
        date_obs,ra,dec,ra_pnt,dec_pnt,slit_path,grat_path,gris_path,ins_mode,exposure
        FROM dbo.raw WHERE {base} AND ({coordinate} OR {pointing}) AND instrument<>'MUSE' ORDER BY instrument,date_obs""",
    "eso-grezzi-box-controllo-muse":"""SELECT TOP 10 dp_id,instrument,dp_cat,ra,dec FROM dbo.raw
        WHERE instrument='MUSE' AND dp_id LIKE 'MUSE.2021-02-06T03:2%' ORDER BY dp_id""",
}

def fetch(item):
    key,query=item
    query_path=root/(key+".adql")
    with query_path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(query+"\n")
    params=urllib.parse.urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="csv",MAXREC="950",QUERY=query))
    try:
        response=urllib.request.urlopen(service+"?"+params,timeout=60)
    except urllib.error.HTTPError as error:
        (root/(key+"-error.txt")).write_bytes(error.read(65536))
        return key,{"httpError":error.code}
    with response:
        payload=response.read(3_000_001)
    if len(payload)>3_000_000 or payload.lstrip().startswith(b"<"):
        raise ValueError(f"{key}: no bounded CSV result: {payload[:800]!r}")
    table=list(csv.DictReader(StringIO(payload.decode("utf-8-sig"))))
    with (root/(key+".csv")).open("xb") as f:
        f.write(payload)
    return key,{"url":service,"sha256":hashlib.sha256(payload).hexdigest(),
                "rows":len(table),"possibleQueryCap":len(table)>=900}

with ThreadPoolExecutor(max_workers=3) as pool:
    records=dict(pool.map(fetch,queries.items()))
with (root/"eso-grezzi-box-ricerca-ottica.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump(records,f,indent=2,sort_keys=True)
    f.write("\n")
print(json.dumps(records))

