"""Produce a scoped receipt from the two fixed MAST dataset responses and headers."""
import hashlib
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).parent
PINS = {
    "prodotti-mast.json": "17c3e7c72494690902f2d0de22974b6361f8a0b971757a746cd069ea8ac4be8b",
    "ibch01ttq-raw.header": "45e0e53d0662abfcd5c91d9a9771c72c8cb102043fa26c89796875be9973a922",
    "ibch01ttq-flt.header": "fcc267d700933072a1e1e20fe62893a7a4b2a9a587852ea6f7712b675333e6d9",
}


def pinned(leaf):
    data = (HERE / leaf).read_bytes()
    if hashlib.sha256(data).hexdigest() != PINS[leaf]:
        raise ValueError(f"Pin differs: {leaf}")
    return data


def main():
    sys.path.insert(0,sys.argv[1])
    from astropy.io.fits import Header
    products = json.loads(pinned("prodotti-mast.json"))["products"]
    by_dataset = {}
    for key in ("IBCH01TTQ","ICZA01060"):
        rows = [r for r in products if r["dataset"] == key and r["access"] == "PUBLIC"
                and r["file_suffix"] in ("RAW","FLT","FLC") and len(r["filename"].split("_")[0]) == 9
                and r["filename"].endswith(".fits")]
        by_dataset[key] = sorted({r["filename"] for r in rows})
    if not by_dataset["IBCH01TTQ"] or not any(name.endswith("_flc.fits") for name in by_dataset["ICZA01060"]):
        raise ValueError("Missing comparison control")
    headers = {}
    for suffix in ("raw","flt"):
        s = io.BytesIO(pinned(f"ibch01ttq-{suffix}.header"))
        a,b = Header.fromfile(s),Header.fromfile(s)
        headers[suffix] = {key:a[key] for key in ("APERTURE","SUBARRAY","CAL_VER","PCTECORR","PCTETAB","CCDAMP","FILTER")}
        headers[suffix].update({key:b[key] for key in ("NAXIS1","NAXIS2","CCDCHIP","LTV1","LTV2")})
    payload = dict(schema="BKL046_NGC1850_F656N_ARCHIVE_CTE_PRODUCTS_V1",pins=PINS,
                   canonicalPublicProducts=by_dataset,earlyExposureHeaders=headers,
                   earlyExposurePublicFLC=any(n.endswith("_flc.fits") for n in by_dataset["IBCH01TTQ"]),
                   photometryPerformed=False,scientificClosures=0)
    with Path(sys.argv[2]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(payload,out,sort_keys=True,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()