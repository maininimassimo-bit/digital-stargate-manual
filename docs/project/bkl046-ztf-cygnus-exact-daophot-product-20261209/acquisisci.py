"""Acquire and verify the exact ZTF DAOPHOT lookup-table product for one frozen exposure."""
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
import sys
from urllib.request import urlopen


REFERENCE = "20180715425949"
LEAF = "ztf_20180715425949_000768_zr_c02_o_q4_sciimgdao.psf"
URL = "https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/2018/0715/425949/" + LEAF
SHA = "04fbfd26b30cafa015a6a249b6fbfcedd0386032af7eb9e9961e63f7b15f1814"
NUMBER = r"[+-]?[0-9]+\.[0-9]+[ED][+-][0-9]{2}"


def validate(raw):
    if len(raw) != 88465 or sha256(raw).hexdigest() != SHA:
        raise ValueError("Frozen IRSA data differs")
    first, second, *rows = raw.decode("ascii").splitlines()
    model, size, parameters, tables, _flag, *_attributes = first.split()
    if (model, size, parameters, tables) != ("GAUSSIAN", "47", "2", "3"):
        raise ValueError("Unexpected DAOPHOT header geometry")
    analytic = [float(field) for field in second.split()]
    if len(analytic) != 2 or not all(isfinite(x) and x > 0 for x in analytic):
        raise ValueError("Invalid analytic coefficients")
    coefficients = []
    for row in rows:
        fields = re.findall(NUMBER, row)
        if not fields or re.sub(NUMBER, "", row).strip():
            raise ValueError("Invalid numeric row in the lookup table")
        coefficients.extend(float(field.replace("D","E")) for field in fields)
    if len(coefficients) != 47**2*3 or not all(isfinite(v) for v in coefficients):
        raise ValueError("Lookup table is incomplete")
    return dict(model=model, lookupSide=47, lookupTables=3, lookupCoefficients=len(coefficients),
                analyticCoefficients=analytic, allCoefficientsFinite=True)


def main(root, report, fetch):
    path = root / LEAF
    if fetch:
        objects = []
        for attempt in range(2):
            with urlopen(URL, timeout=15) as response:
                if response.status != 200 or response.geturl() != URL:
                    raise ValueError("Unexpected IRSA response")
                raw = response.read(100000)
                validate(raw)
                objects.append(raw)
        if objects[0] != objects[1]:
            raise ValueError("IRSA downloads differ")
        with path.open("xb") as writer:
            writer.write(objects[0])
    raw = path.read_bytes()
    result = dict(schema="BKL046_ZTF_EXACT_DAOPHOT_PRODUCT_V1", visit=REFERENCE,
                  file=LEAF, source=URL, bytes=len(raw), sha256=sha256(raw).hexdigest(),
                  verified=validate(raw), centralFitsRecovered=False, convertedToKernel=False,
                  fourVisitTransferQualified=False, nativeExecutions=0, scientificClosures=0)
    with report.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), "--acquire" in sys.argv[3:])
