"""Archive MAST products linked to the HD123657 NGSL FITS history."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen
import zipfile

ARCHIVE_SHA = "cd516e610666148956534ce321acfeb1f2e4d77932103152373956ef814aac47"
MEMBER_SHA = "a6bc5a7847772d726f6abb791ddafa8e6301dfa40bb179593f29f667b9a3eda6"
PRODUCTS = ("raw", "flt", "x1d", "sx1")
KEYS = ("PROPOSID", "CAL_VER", "APERTURE", "TEXPSTRT", "TEXPEND",
        "X1DCORR", "FRNGCORR", "FLATCORR", "PHOTCORR", "CENWAVE", "EXPTIME")


def inspect(root, item, fits, acquire):
    obsid, grating, product = item
    leaf = f"{obsid}_{product}.fits"
    path = root / leaf
    url = "https://mast.stsci.edu/api/v0.1/Download/file?" + urlencode({"uri": "mast:HST/product/" + leaf})
    entry = {"rootname": obsid, "grating": grating, "product": product, "file": leaf, "url": url}
    if not acquire and not path.exists():
        return {**entry, "state": "HTTP_404_CONFIRMED_AT_ACQUISITION"}
    new = not path.exists()
    if new:
        try:
            with urlopen(url, timeout=18) as response:
                raw = response.read(64_000_001)
        except HTTPError as err:
            if err.code != 404 or product not in ("x1d", "sx1"):
                raise
            return {**entry, "state": "HTTP_404_CONFIRMED_AT_ACQUISITION"}
    else:
        raw = path.read_bytes()
    if len(raw) > 64_000_000 or not raw.startswith(b"SIMPLE  ="):
        raise ValueError(f"Unexpected payload: {leaf}")
    with fits.open(io.BytesIO(raw), memmap=False) as hdu:
        hdu.verify("exception")
        h = hdu[0].header
        if (h["ROOTNAME"].lower() != obsid or h["OPT_ELEM"] != grating or h["INSTRUME"] != "STIS"
                or h["TARGNAME"] != "HD123657" or not 52910.39 <= h["TEXPSTRT"] <= h["TEXPEND"] <= 52910.412):
            raise ValueError(f"Unexpected FITS identity: {leaf}")
        science = [{"extver": ext.ver, "shape": list(ext.shape), "obsUnits": ext.header.get("BUNIT")}
                   for ext in hdu[1:] if ext.name == "SCI"]
        if not science:
            raise ValueError(f"No science extensions: {leaf}")
        entry.update(state="IDENTITY_VERIFIED", bytes=len(raw), sha256=sha256(raw).hexdigest(),
                     header={k:h.get(k) for k in KEYS}, science=science)
    if new:
        with path.open("xb") as stream:
            stream.write(raw)
    if path.read_bytes() != raw:
        raise ValueError(f"Readback differs: {leaf}")
    return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--ngsl", type=Path)
    parser.add_argument("--acquire", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    ngsl = args.ngsl or root.parent / "BKL046-GaiaXP-coorte-NGSL-v573" / "ngsl-v2.zip"
    sys.path.insert(0, str(args.site.resolve()))
    from astropy.io import fits

    archive = ngsl.read_bytes()
    if sha256(archive).hexdigest() != ARCHIVE_SHA:
        raise ValueError("NGSL archive changed")
    with zipfile.ZipFile(io.BytesIO(archive)) as library:
        data = library.read("h_stis_ngsl_hd123657_v2.fits")
    if sha256(data).hexdigest() != MEMBER_SHA:
        raise ValueError("NGSL member changed")
    with fits.open(io.BytesIO(data), memmap=False) as hdu:
        items = []
        for line in hdu[0].header["HISTORY"]:
            fields = line.split()
            if len(fields) == 3 and fields[0].endswith("_raw.fits") and fields[1] in ("G430L", "G750L"):
                items.append((fields[0].removesuffix("_raw.fits"), fields[1]))
    if items != [("o8ruaybsq","G430L"), ("o8ruaybtq","G430L"), ("o8ruaybuq","G750L"), ("o8ruaybvq","G750L")]:
        raise ValueError("Exposure roster changed")
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(inspect,root,(obsid,grating,product),fits,args.acquire)
                for obsid,grating in items for product in PRODUCTS]
        records = [job.result() for job in jobs]
    if not args.acquire:
        frozen = json.loads((root / "acquisizione.json").read_bytes())
        statuses = {(r["rootname"],r["product"]):r["state"] for r in frozen["products"]}
        for rec in records:
            key = rec["rootname"], rec["product"]
            if rec["state"] != statuses[key]:
                raise ValueError(f"Archived product missing or availability changed: {key}")
    result = {"schema": "BKL046-NGSL-STIS-MAST-exposures-v1", "target": "HD123657",
              "ngslMemberSha256": MEMBER_SHA, "products": records,
              "ngslCustomExtractedSpectraAvailable": False, "scientificClosures": 0}
    out = (json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    file = root/"acquisizione.json"
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(out)
    if file.read_bytes()!=out:
        raise ValueError("Nonreproducible inventory")
    print(json.dumps({"sha256":sha256(out).hexdigest(),
                      "verifiedProducts":sum(r["state"]=="IDENTITY_VERIFIED" for r in records),
                      "notFound":sum(r["state"]=="HTTP_404_CONFIRMED_AT_ACQUISITION" for r in records),
                      "flt": [r for r in records if r["product"]=="flt"]}))
if __name__ == "__main__":
    main()
