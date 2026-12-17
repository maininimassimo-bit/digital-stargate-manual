"""Retrieve and count the bounded NGC2808 Gaia DR3 catalogue via GAVO TAP."""
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

BASE = "https://dc.g-vo.org/tap/sync"
FIELDS = ("source_id", "ra", "dec", "pmra", "pmdec", "ref_epoch", "phot_g_mean_mag", "ruwe")
folder = Path(__file__).resolve().parent

def query(adql):
    url = BASE + "?" + urlencode(dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", MAXREC=50000, QUERY=adql))
    with urlopen(url, timeout=35) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError("Unexpected TAP response")
        blob = response.read(8_000_001)
    if len(blob) > 8_000_000:
        raise ValueError("Catalogue too large")
    return blob

def main():
    adql = (folder / "gaia-ngc2808.adql").read_text(encoding="ascii")
    count = query("SELECT COUNT(*) AS total_sources\nFROM " + adql.split("\nFROM ", 1)[1].split("\nORDER BY ", 1)[0])
    expected = int(next(csv.DictReader(StringIO(count.decode("utf-8-sig"))))["total_sources"])
    payload = query(adql)
    reader = csv.DictReader(StringIO(payload.decode("utf-8-sig")))
    rows = list(reader)
    ids = [int(row["source_id"]) for row in rows]
    if tuple(reader.fieldnames) != FIELDS or not 100 < len(ids) == len(set(ids)) == expected < 50_000:
        raise ValueError("Catalogue count or schema mismatch")
    for name, data in (("gaia-ngc2808.csv", payload), ("gaia-ngc2808-count.csv", count)):
        with (folder / name).open("xb") as stream:
            stream.write(data)
    print(expected, sha256(payload).hexdigest())

if __name__ == "__main__":
    main()

