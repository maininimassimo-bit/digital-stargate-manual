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
coordinate="(r.ra BETWEEN 76.89 AND 77.45 AND r.dec BETWEEN -68.866 AND -68.665)"
pointing="(r.ra_pnt BETWEEN 76.89 AND 77.45 AND r.dec_pnt BETWEEN -68.866 AND -68.665)"
fields="instrument,dp_tech,COUNT(*) AS n"
base="dp_cat='SCIENCE' AND (instrument IN ('FLAMES','GIRAFFE','UVES','XSHOOTER','FORS1','FORS2','EFOSC','HARPS','ESPRESSO','VIMOS','MUSE') OR dp_tech LIKE '%SPEC%')"
queries={
    "eso-giraffe-configurazioni-valide":f"""SELECT TOP 400 r.dp_id,r.prog_id,r.target,r.date_obs,r.ra,r.dec,r.dp_tech,
         g.ins_slit_name,g.ins_grat_id,g.ins_grat_name,g.ins_grat_wlen,g.lambda_min,g.lambda_max,g.ins_mode
         FROM dbo.raw AS r JOIN ist.giraffe AS g ON r.dp_id=g.dp_id
         WHERE r.instrument='GIRAFFE' AND r.dp_cat='SCIENCE' AND ({coordinate} OR {pointing})
         """,
    "eso-uves-configurazioni-valide":f"""SELECT TOP 400 r.dp_id,r.prog_id,r.target,r.date_obs,r.ra,r.dec,r.dp_tech,
         g.ins_slit1_name,g.slit_len,g.slit_wid,g.grat_wlen,g.lambda_min,g.lambda_max,g.ins_mode
         FROM dbo.raw AS r JOIN ist.uves AS g ON r.dp_id=g.dp_id
         WHERE r.instrument='UVES' AND r.dp_cat='SCIENCE' AND ({coordinate} OR {pointing})
         """,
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
with (root/"eso-flames-configurazioni-valide.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump(records,f,indent=2,sort_keys=True)
    f.write("\n")
print(json.dumps(records))



