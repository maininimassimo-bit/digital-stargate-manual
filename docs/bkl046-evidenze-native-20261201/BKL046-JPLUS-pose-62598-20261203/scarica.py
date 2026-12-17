from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from urllib.request import urlopen


TILES = {"62586":"J0378","62594":"J0395"}
BASE = "https://archive.cefca.es/catalogues/vo/siap/jplus-dr2/reduced/get_fits"


def main():
    root, inventory = map(Path,sys.argv[1:])
    raw=inventory.read_bytes()
    rows=[row for row in csv.DictReader(StringIO("\n".join(raw.decode().splitlines()[1:])))
          if row["TILE_ID"] in TILES]
    if len(rows)!=6 or len({r["RC_ID"] for r in rows})!=6:
        raise ValueError("Expected three exposures per band")
    rows.sort(key=lambda r:(r["TILE_ID"],r["OBSERVATION_DATE"]))
    def download(row):
        ident=row["RC_ID"]
        if not ident.isdigit():raise ValueError("Invalid archive ID")
        url=f"{BASE}?id={ident}"
        p=root/f"{ident}.fz"
        temp=root/f"{ident}.partial"
        acc=sha256()
        total=0
        if p.exists() or temp.exists():raise ValueError("Use a new archive directory")
        with urlopen(url,timeout=25) as source, temp.open("xb") as dest:
            if source.headers.get_content_type()!="image/fits":raise ValueError("Invalid content type")
            while chunk:=source.read(1_048_576):
                total+=len(chunk)
                if total>450_000_000:raise ValueError("Exceeded size cap")
                acc.update(chunk)
                dest.write(chunk)
        if total<10_000_000 or total%2880!=0:raise ValueError("Incomplete FITS payload")
        temp.rename(p)
        print(f"{ident} {TILES[row['TILE_ID']]}: {total} bytes",file=sys.stderr,flush=True)
        return dict(rcId=ident,band=TILES[row["TILE_ID"]],tileId=row["TILE_ID"],filename=p.name,
                    exposureName=row["name"],exposureDate=row["OBSERVATION_DATE"],catalogueChecksum=row["CHECKSUM"],
                    catalogueDatasum=row["DATASUM"],url=url,bytes=total,sha256=acc.hexdigest())
    with ThreadPoolExecutor(3) as pool:
        result=list(pool.map(download,rows))
    print(json.dumps(dict(schema="BKL046_JPLUS_DR2_INDIVIDUAL_EXPOSURES_V1",
                          exposureInventorySha256=sha256(raw).hexdigest(),frames=result),indent=2))


if __name__=="__main__":
    main()
