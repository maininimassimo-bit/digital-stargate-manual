import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request

root=Path(sys.argv[1])
query=(root/"query.adql").read_text(encoding="utf-8")
url="https://gea.esac.esa.int/tap-server/tap/sync"
args={"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"csv","MAXREC":"10000","QUERY":query}
target=url+"?"+urllib.parse.urlencode(args)
with urllib.request.urlopen(target,timeout=45) as response:
    raw=response.read(5_000_001)
    if response.status != 200 or len(raw)>5_000_000:
        raise ValueError("Invalid response size or status")
header=raw.decode("utf-8-sig")
reader=csv.DictReader(io.StringIO(header))
required={"source_id","ra","dec","ref_epoch","ra_error","dec_error","pmra","pmdec","phot_g_mean_mag","ruwe","duplicated_source"}
if set(reader.fieldnames or [])!=required:
    raise ValueError("Unexpected Gaia columns")
rows=list(reader)
if not 0<len(rows)<10000 or len({int(row["source_id"]) for row in rows})!=len(rows):
    raise ValueError("Unexpected Gaia source count or IDs")
with (root/"gaia-dr3.csv").open("xb") as stream:
    stream.write(raw)
report=dict(source="ESA/Gaia/DPAC, Gaia DR3, ESA Gaia Archive",queryUrl=target,
            returnedRows=len(rows),byteLength=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
            retrievedUtc=datetime.now(timezone.utc).isoformat())
with (root/"acquisizione.json").open("x",encoding="utf-8") as stream:
    json.dump(report,stream,indent=2)
print(json.dumps(report))