"""Compare an integrated DAOPHOT basis plus half-pixel lookup with the exact FITS."""
from hashlib import sha256
from io import BytesIO
import json
from math import erf, pi, sqrt
from pathlib import Path
import re
import sys


DAO_SHA = "db356d2894150e992a8134c276a83920ddd5c7ceaff13fee345d265d1847a951"
FITS_SHA = "d45e6239ccb8e464ba7a860c6f1b30541c52a77df2f9bd0e3023b083a5128379"
NUMBER = r"[+-]?[0-9]+\.[0-9]+[ED][+-][0-9]{2}"


def exact(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def integral(grid, sigma):
    scale = sqrt(2)*sigma
    return [sigma*sqrt(pi/2)*(erf((x+.5)/scale)-erf((x-.5)/scale)) for x in grid]


def main(daofile, fitsfile, runtime, output):
    sys.path.insert(0,str(runtime))
    from astropy.io import fits
    import numpy as np

    first, params, *rows = exact(daofile,DAO_SHA).decode("ascii").splitlines()
    model, width, nparams, tables, flag, magnitude, height, *_ = first.split()
    if (model,width,nparams,tables,flag) != ("GAUSSIAN","47","2","3","0"):
        raise ValueError("Unexpected DAOPHOT header")
    sx, sy = map(float,params.split())
    if not (sx>0 and sy>0 and float(height)>0):
        raise ValueError("Unexpected model scale")
    lookup = np.array([float(v.replace("D","E")) for row in rows for v in re.findall(NUMBER,row)]).reshape(3,47,47)
    if not np.isfinite(lookup).all():
        raise ValueError("Non-finite lookup")
    with fits.open(BytesIO(exact(fitsfile,FITS_SHA)),memmap=False) as file:
        published = file[0].data.astype(float)
    if published.shape!=(23,23) or not np.isfinite(published).all() or abs(float(published.sum())-1)>1e-6:
        raise ValueError("Invalid central stamp")
    grid = range(-11,12)
    gaussian = float(height)*np.outer(integral(grid,sy),integral(grid,sx))
    options = {"integratedGaussian":gaussian, "integratedGaussianPlusCentralLookup":gaussian+lookup[0,1::2,1::2]}
    comparisons = {}
    for model, array in options.items():
        prediction = array / array.sum()
        residual = prediction-published
        comparisons[model] = dict(center=float(prediction[11,11]),
                                  l1=float(np.abs(residual).sum()),
                                  rmsePerPixel=float(np.sqrt(np.mean(residual**2))),
                                  maxAbsolute=float(np.max(np.abs(residual))),
                                  pixelwiseEqual=bool(np.array_equal(prediction,published)))
    result = dict(schema="BKL046_ZTF_DAO_CENTRAL_FITS_AGREEMENT_DIAGNOSTIC_V1",
                  reference="20180701398715",daophotSha256=DAO_SHA,centerFitsSha256=FITS_SHA,
                  archiveCenter=float(published[11,11]), comparisons=comparisons,
                  fittedToReference=False, reconstructionVerified=False, july15ModelSubstituted=False,
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
