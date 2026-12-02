"""Check archived WFC3 primary-header ranges for the direct exposures."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys


PINS = {
    "idcf06nlq": "b18da74d8119df97a831d805f0e4bca4e3555cf50aeb93444672cab7e9b19986",
    "id0r09coq": "722af5328db6361b9ea435a3c90eee76698404876d72075b29cac0d78b23c703",
    "id0r10cuq": "616fbda3755dd38a0b37a49dee5bbdf67c04bce4b22846e3be468b75cb52b65d",
}


def summarize(path, fits):
    rows = json.loads((path / "riscontro.json").read_bytes())["candidates"]
    direct = {row["dataset"].lower(): row for row in rows if row["dataset"].lower().endswith("q")}
    if direct.keys() != PINS.keys() or len(rows) != 13:
        raise ValueError("Unexpected candidate set")
    if min(row["centerDistanceArcsec"] for row in rows) <= 300 or any(
        row["observationTarget"] not in {"DARK", "DARK-NM"} for row in rows
    ):
        raise ValueError("MAST label or separation differs")
    receipts = []
    for root, pin in PINS.items():
        data = (path / f"{root}-raw.header").read_bytes()
        if len(data) != 28800 or hashlib.sha256(data).hexdigest() != pin:
            raise ValueError("Header range mismatch")
        h = fits.Header.fromfile(io.BytesIO(data))
        if (h["ROOTNAME"] != root or h["PROPOSID"] != direct[root]["program"] or
                h["IMAGETYP"] != "DARK" or h["FILTER"] not in direct[root]["filters"]):
            raise ValueError("WFC3 header differs")
        receipts.append(dict(dataset=root, program=h["PROPOSID"], imageType=h["IMAGETYP"],
                             filter=h["FILTER"], byteRange=[0, 28799], sha256=pin))
    return dict(candidates=13, mastDarkLabels=13, rawPrimaryHeadersVerified=receipts,
                countsMeasured=False, scientificClosures=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.site.resolve()))
    from astropy.io import fits
    print(json.dumps(summarize(args.directory, fits), indent=2))