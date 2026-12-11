"""Retrieve a frozen, bounded ESA Gaia DR3 table without account credentials."""
import csv,hashlib,io,json,sys,urllib.parse,urllib.request
from pathlib import Path

BASE="https://gaia.ari.uni-heidelberg.de/tap/sync"
def main(query,output):
    adql=query.read_text(encoding="ascii")
    request=BASE+"?"+urllib.parse.urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="csv",QUERY=adql))
    with urllib.request.urlopen(request,timeout=35) as response:
        payload=response.read(4_000_001)
        if response.status!=200 or len(payload)>4_000_000:
            raise ValueError("Unexpected DAO response")
    rows=list(csv.DictReader(io.StringIO(payload.decode("utf-8-sig"))))
    if not rows or set(rows[0])!={"source_id","ra","dec","ref_epoch","ra_error","dec_error","pmra",
      "pmdec","pmra_error","pmdec_error","ruwe","astrometric_params_solved","phot_g_mean_mag","parallax"}:
        raise ValueError("Wrong Gaia response")
    if len(rows)>=20000 or len({r["source_id"] for r in rows})!=len(rows):
        raise ValueError("Catalogue truncated or duplicated")
    with output.open("xb") as f:
        f.write(payload)
    print(json.dumps(dict(rows=len(rows),sha256=hashlib.sha256(payload).hexdigest(),bytes=len(payload))))

if __name__=="__main__":
    main(*(Path(p) for p in sys.argv[1:]))
