"""Retrieve only primary plus S1 detector from three raw NOIRLab exposures."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from urllib.request import urlopen

from astropy.io import fits

BASE = "https://astroarchive.noirlab.edu/api/retrieve/"
MD5 = {809856: "2fb06f3de4d301d50efeda994dd60bde",
       809831: "e61221afe3ede6df2ecffe9b74c5e58f",
       809850: "c0d96cfb72b64d5aa08ddb3354ea536d"}


def retrieve(directory, exp):
    info = {"exposure": exp, "archiveParentMd5": MD5[exp]}
    for index in (1,):
        url = f"{BASE}{MD5[exp]}/?hdus=0,{index}"
        with urlopen(url, timeout=70) as response:
            data = response.read(26_000_001)
        if len(data) > 26_000_000 or not data.startswith(b"SIMPLE  ="):
            raise ValueError(f"{exp}: response is not a bounded single HDU FITS file")
        with fits.open(io.BytesIO(data), memmap=False) as stack:
            if len(stack) != 2 or stack[0].header["EXPNUM"] != exp:
                raise ValueError(f"{exp}: FITS hierarchy or exposure differs")
            h = stack[1].header
            if (h.get("CCDNUM"), h.get("EXTNAME")) != (25, "S1"):
                continue
            keys = ("CCDNUM", "EXTNAME", "DATASEC", "DATASECA", "DATASECB", "DETSEC", "DETSECA", "DETSECB",
                    "SATURATA", "SATURATB", "SATURATE", "GAIN", "GAINA", "GAINB", "AMPSECA", "AMPSECB",
                    "BIASSECA", "BIASSECB", "TRIMSEC", "TRIMSECA", "TRIMSECB", "BZERO", "BSCALE", "BUNIT")
            selected = {k: h[k] for k in keys if k in h}
            info.update(url=url, selectedHdu=index, header=selected)
        name = f"decam-{exp}-raw-s1.fits"
        out = directory / name
        with out.open("xb") as f:
            f.write(data)
        return info | {"file": name, "bytes": len(data), "sha256": sha256(data).hexdigest()}
    raise ValueError(f"{exp}: S1 not found among the selected HDUs")


def main(directory):
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(lambda exp: retrieve(directory, exp), MD5))
    with (directory / "raw-detectors.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"source": BASE, "rawParentFullyDownloaded": False, "exposures": records}, f, indent=2)
        f.write("\n")
    for row in records:
        print(row, flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))