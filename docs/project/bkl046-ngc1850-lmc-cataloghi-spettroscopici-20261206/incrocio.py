"""Cross-match source 617 to the published LMC optical spectroscopy catalogues."""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
import astropy.units as u

CATALOGS = {
    "reid-hot": {"J/MNRAS/425/355/catalog": "RPs"},
    "reid-pn": {"J/MNRAS/373/521/table6": "[RP2006]", "J/MNRAS/373/521/table7": "[RP2006]"},
    "evans": {"J/A+A/584/A5/table2": "AAO"},
}
TARGET = SkyCoord(77.168554053*u.deg, -68.765457977*u.deg)


def read(raw, selected):
    result = {}
    groups = raw.decode("utf-8-sig").replace("\n#Table", "\n#SPLIT#Table").split("#SPLIT")
    for group in groups:
        table = next((line[7:].strip() for line in group.splitlines() if line.startswith("#Name: ")), "")
        if table not in selected:
            continue
        lines = [line for line in group.splitlines() if line and not line.startswith("#")]
        assert lines[0].startswith("_RAJ2000\t_DEJ2000")
        assert len(lines) > 3
        assert set(lines[2].replace("\t", "")) == {"-"}
        source = csv.DictReader(io.StringIO("\n".join([lines[0], *lines[3:]])), delimiter="\t")
        available, no_coordinates = [], 0
        for row in source:
            x, y = row["_RAJ2000"].strip(), row["_DEJ2000"].strip()
            if not x or not y:
                no_coordinates += 1
                continue
            ra, dec = float(x), float(y)
            coords = SkyCoord(ra*u.deg,dec*u.deg,frame="icrs")
            available.append(dict(source=row[selected[table]].strip(), ra=ra, dec=dec,
                                  separationArcsec=float(TARGET.separation(coords).arcsec)))
        assert len(available) < 1500
        ranked = sorted(available, key=lambda x:(x["separationArcsec"],x["source"]))
        result[table] = dict(rows=len(available)+no_coordinates, unlocated=no_coordinates,
                             withinOneArcsec=sum(x["separationArcsec"] <= 1 for x in ranked),
                             withinTwoArcsec=sum(x["separationArcsec"] <= 2 for x in ranked),
                             nearest=ranked[:5])
    if set(result) != set(selected):
        raise ValueError(f"Missing selected table: {set(selected)-set(result)}")
    return result


def main(directory, output):
    reports = {}
    for file, tables in CATALOGS.items():
        raw = (directory / f"{file}.tsv").read_bytes()
        reports[file] = dict(responseSha256=sha256(raw).hexdigest(), tables=read(raw,tables))
    result = dict(schema="BKL046_NGC1850_617_LMC_SPECTROSCOPIC_CATALOG_CROSSMATCH_V1",
                  targetEDR3="4661271076597871488", targetICRS=[TARGET.ra.deg,TARGET.dec.deg],
                  catalogues=reports, archivalCoverageExhaustive=False, independentSpectrumQualified=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
