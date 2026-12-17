"""Verify the additional exact IRSA products without evaluating a surrogate PSF."""
from hashlib import sha256
from io import BytesIO
import json
from math import isfinite
from pathlib import Path
import re
import sys


FILES = {
    "20180701398715": ("ztf_20180701398715_000768_zr_c02_o_q4_sciimgdao.psf", "db356d2894150e992a8134c276a83920ddd5c7ceaff13fee345d265d1847a951",
                       "https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/2018/0701/398715/ztf_20180701398715_000768_zr_c02_o_q4_sciimgdao.psf?gzip=true"),
    "20180814427847": ("ztf_20180814427847_000768_zr_c02_o_q4_sciimgdaopsfcent.fits", "820b3bacdd0640a4d682aba130d85a10f21829e81d9067d1bfc7201df6998bf4",
                       "https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/2018/0814/427847/ztf_20180814427847_000768_zr_c02_o_q4_sciimgdaopsfcent.fits?gzip=true"),
}
LOG_SHA = "a6555c2b0951884ba1c4002794f9af1bf472aee722fd9829788e22191f778b09"
NUMBER = r"[+-]?[0-9]+\.[0-9]+[ED][+-][0-9]{2}"


def exact(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def main(root, assets, runtime, output):
    sys.path.insert(0,str(runtime))
    from astropy.io import fits
    import numpy as np

    rows = {}
    for visit, (name,digest,url) in FILES.items():
        raw = exact(root/name,digest)
        rows[visit] = dict(leaf=name, sha256=digest, source=url, bytes=len(raw))
        if name.endswith(".psf"):
            first, second, *lookup = raw.decode("ascii").splitlines()
            if first.split()[:5] != ["GAUSSIAN","47","2","3","0"]:
                raise ValueError("Unexpected DAOPHOT header")
            analytic = [float(field) for field in second.split()]
            values = []
            for line in lookup:
                fields = re.findall(NUMBER,line)
                if not fields or re.sub(NUMBER,"",line).strip():
                    raise ValueError("Invalid DAOPHOT lookup row")
                values.extend(float(field.replace("D","E")) for field in fields)
            if len(analytic) != 2 or len(values) != 6627 or not all(isfinite(x) for x in values+analytic):
                raise ValueError("Incomplete DAOPHOT lookup table")
            rows[visit].update(analyticCoefficients=analytic, tables=3, width=47, values=len(values))
        else:
            log = exact(assets/"ztf_20180814427847_000768_zr_c02_o_q4_sciimlog.txt",LOG_SHA)
            fwhm, = re.findall(rb"fwhm=([\d.]+) pix, snrlim=5, sigmapix=", log)
            with fits.open(BytesIO(raw),memmap=False) as file:
                file.verify("exception")
                image = file[0].data
                if image.shape != (23,23) or not np.isfinite(image).all() or abs(float(image.sum())-1)>1e-6:
                    raise ValueError("Invalid archived PSF central stamp")
                if abs(float(fwhm)-float(file[0].header["FWHM"]))>1e-7:
                    raise ValueError("PSF and exposure log differ")
                rows[visit].update(shape=list(image.shape), pixelSum=float(image.sum()), fwhm=float(fwhm),
                                   processingLogSha256=LOG_SHA)
    result = dict(schema="BKL046_CYGNUS_ADDITIONAL_EXACT_PSF_INPUTS_V1", products=rows,
                  verifiedCentralPsfVisits=["20180701398715","20180730366562","20180814427847"],
                  july15CentralFitsUnavailable=True, fourVisitTransferQualified=False,
                  scientificClosures=0,nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
