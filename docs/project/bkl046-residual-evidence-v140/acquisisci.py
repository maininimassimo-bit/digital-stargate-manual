import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

root=Path(sys.argv[1])
query=(root/"query.adql").read_text(encoding="ascii")
url="https://gaia.ari.uni-heidelberg.de/tap/sync?"+urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="csv",QUERY=query))
with urlopen(url,timeout=30) as response:
    assert response.status==200
    raw=response.read(12_000_001)
assert len(raw)<12_000_001
rows=list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
assert len(rows)==len({r["source_id"] for r in rows}) and len(rows)<40000
assert "parallax_pmdec_corr" in rows[0]
with (root/"gaia-covarianza.csv").open("xb") as f:
    f.write(raw)
print(sha256(raw).hexdigest(),len(raw))
