"""Stage broader DeMCELS N662 pairs and Gaia DR3 catalogues for four fields."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen

from astropy.coordinates import SkyCoord

ACQUISITION = "f9c79e81407ee7b37f48ad9a35169fac00feafd65e65ac8a2a5b194fc59e296e"
TARGETS = {"LMC-SMP-16", "LMC-SMP-31", "LMC-SMP-34", "LMC-SMP-71"}
GAIA = "https://gea.esac.esa.int/tap-server/tap/sync"
NOIR = "https://datalab.noirlab.edu/svc/cutout"


def stage(root, name, url, is_fits):
    path = root / name
    if not path.exists():
        for attempt in range(3):
            try:
                with urlopen(url, timeout=40) as response:
                    if urlsplit(response.geturl()).hostname != urlsplit(url).hostname:
                        raise ValueError("Unexpected archive redirect")
                    raw = response.read(14_000_001)
                if not 0 < len(raw) <= 14_000_000 or (is_fits and not raw.startswith(b"SIMPLE  =")):
                    raise ValueError("Archive reply is not the expected file")
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)
        with path.open("xb") as file:
            file.write(raw)
    data = path.read_bytes()
    return dict(name=name, url=url, sha256=sha256(data).hexdigest(), bytes=len(data))


def field(directory, item):
    position = SkyCoord(*item["hstTargetJ2000"], unit=("hourangle", "deg"))
    ra, dec = position.ra.deg, position.dec.deg
    sql = ("SELECT TOP 6000 source_id,ra,dec,phot_g_mean_mag,pmra,pmdec,ruwe,duplicated_source "
           "FROM gaiadr3.gaia_source WHERE phot_g_mean_mag<20.6 "
           f"AND 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{ra:.10f},{dec:.10f},0.05)) ORDER BY source_id")
    cat = GAIA + "?" + urlencode(dict(REQUEST="doQuery", FORMAT="csv", LANG="ADQL", QUERY=sql, MAXREC=6000))
    catalog = stage(directory, item["target"] + "-gaia.csv", cat, False)
    if len((directory / catalog["name"]).read_text(encoding="utf-8-sig").splitlines()) >= 6001:
        wide_sql = sql.replace("TOP 6000", "TOP 14000")
        wide = GAIA + "?" + urlencode(dict(REQUEST="doQuery", FORMAT="csv", LANG="ADQL", QUERY=wide_sql, MAXREC=14000))
        catalog = stage(directory, item["target"] + "-gaia-wide.csv", wide, False)
    pairs = []
    for tile, products in item["demcelsTiles"].items():
        selected = [(kind, next((p for p in products if f".N662.{tag}." in p["file"]), None))
                    for kind, tag in (("short", "t030"), ("long", "t800"))]
        if any(product is None for _, product in selected):
            continue
        files = {}
        for kind, product in selected:
            name = product["file"].removeprefix(item["target"] + "-")
            query = urlencode(dict(col="demcels_dr1", siaRef=name, extn=0,
                                   POS=f"{ra:.9f},{dec:.9f}", SIZE="0.058,0.058"), safe=",/")
            filename = item["target"] + "-" + name
            files[kind] = stage(directory, filename, NOIR + "?" + query, True)
        pairs.append(dict(tile=tile, images=files))
    return dict(target=item["target"], positionDegrees=[ra, dec], catalog=catalog, pairs=pairs)


def main(acquisition, directory, output):
    raw = acquisition.read_bytes()
    if sha256(raw).hexdigest() != ACQUISITION:
        raise ValueError("Different prior acquisition")
    rows = [item for item in json.loads(raw)["report"] if item["target"] in TARGETS]
    assert len(rows) == 4
    with ThreadPoolExecutor(max_workers=4) as pool:
        report = list(pool.map(lambda row: field(directory, row), rows))
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"schema": "BKL046_DEMCELS_N662_GAIA_MATCHED_DATA_V1",
                   "acquisitionSha256": ACQUISITION, "fields": report}, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

