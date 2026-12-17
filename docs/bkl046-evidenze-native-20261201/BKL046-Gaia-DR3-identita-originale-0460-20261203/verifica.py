import csv
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen
from zipfile import ZipFile


PIN = "49940c393d2c08f39ef8809bc7179b7d5ada2980b233c4791b0e64316784d568"
ENDPOINT = "https://gea.esac.esa.int/tap-server/tap/sync"
COLS = ("source_id, ref_epoch, ra, dec, parallax, pmra, pmdec, phot_g_mean_mag, "
        "phot_bp_mean_mag, phot_rp_mean_mag, has_xp_continuous, has_xp_sampled")


def angular_arcsec(a, b):
    ra1, de1, ra2, de2 = map(math.radians, (a["ra"], a["dec"], float(b["ra"]), float(b["dec"])))
    half = math.sin((de2 - de1) / 2)**2 + math.cos(de1) * math.cos(de2) * math.sin((ra2 - ra1) / 2)**2
    return math.degrees(2 * math.asin(math.sqrt(half))) * 3600


def main():
    archive, output, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    if mode not in {"acquire", "replay"}:
        raise ValueError("Expected acquire or replay")
    with ZipFile(archive) as z:
        native = z.read("originali/0460.json")
    if sha256(native).hexdigest() != PIN:
        raise ValueError("Historical original changed")
    result = []
    queries = []
    for row in json.loads(native)["sources"]:
        ident = row["rowIndex"]
        adql = (f"SELECT TOP 32 {COLS} FROM gaiadr3.gaia_source "
                f"WHERE 1=CONTAINS(POINT('ICRS',ra,dec),"
                f"CIRCLE('ICRS',{row['ra']:.11f},{row['dec']:.11f},0.000555555555556))")
        csv_path = output / f"esa-{ident}.csv"
        if mode == "acquire":
            query = urlencode({"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"csv","QUERY":adql})
            with urlopen(ENDPOINT + "?" + query, timeout=30) as resp:
                response = resp.read(100_001)
            if len(response) > 100_000:
                raise ValueError("Unexpected TAP response size")
        else:
            response = csv_path.read_bytes()
        choices = list(csv.DictReader(StringIO(response.decode("utf-8-sig"))))
        if not 0 < len(choices) < 32 or "source_id" not in choices[0]:
            raise ValueError("Incomplete or invalid cone search")
        distances = sorted((angular_arcsec(row, item), item["source_id"], item) for item in choices)
        distance, source_id, match = distances[0]
        if len(choices) != 1 or distance > 0.1:
            raise ValueError("Positional identification is not unique")
        if mode == "acquire":
            with csv_path.open("xb") as file:
                file.write(response)
        keys = dict(parallaxMas="parallax", pmRAMasPerYr="pmra", pmDecMasPerYr="pmdec",
                    G="phot_g_mean_mag", BP="phot_bp_mean_mag", RP="phot_rp_mean_mag")
        differences = {src: round(row[src] - float(match[dst]), 10) for src, dst in keys.items()}
        result.append(dict(nativeRow=ident, gaiaDr3SourceId=source_id, alternatives=len(choices),
                           angularSeparationArcsec=round(distance, 9), refEpoch=float(match["ref_epoch"]),
                           hasXPContinuous=match["has_xp_continuous"].strip().lower() in {"true", "1"},
                           hasXPSampled=match["has_xp_sampled"].strip().lower() in {"true", "1"},
                           nativeMinusESA=differences))
        queries.append(dict(nativeRow=ident, adql=adql, responseSha256=sha256(response).hexdigest()))
    print(json.dumps(dict(schema="BKL046_GAIADR3_HISTORICAL_NATIVE_ROW_IDENTITY_V1",
                          sourceArchiveMemberSha256=PIN, endpoint=ENDPOINT, queries=queries, matches=result,
                          spectraRepublished=False, scientificClosures=0), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
