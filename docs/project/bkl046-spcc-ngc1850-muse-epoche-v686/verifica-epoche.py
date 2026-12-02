"""Check MUSE field registration and target coverage in four independent visits."""

import contextlib
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import warnings

ENGINE_PIN = "9509334988f2df9a1903766f818024a7f9b349c04d18b1d55ecf182be0c30752"
ESO_PIN = "428e9c2f75ec407d41c284581da7393f14422ca7846eb72b51eb648ec9366598"
PRODUCTS = (
    ("2019-02-12T00:08:39.797","f8145f76c9afba9d028b4cf54ca93781e9a1e906d7dccbb2ae4cbdf014fe38d8"),
    ("2019-04-10T01:04:33.582","c37cc0f96e4ba24e090afa3cee7dd3526b236330214e38bd327fabd020f1c8a2"),
    ("2021-01-13T08:48:35.461","1b5fff5f24df48029164fb40d8b4593f591cf2736adf1245c704cd1bd8209da0"),
    ("2021-02-13T07:56:11.639","801793a44903937cf2a2b994aaff6e454e22745c6a76cd6cde3f046dd657db2c"),
)


def verified(path, pin):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def run(root, work, index):
    suffix, pin = PRODUCTS[index-1]
    product = f"ivo://eso.org/ID?ADP.{suffix}"
    source = verified(root/"BKL046-SPCC-NGC1850-MUSE-v682/eso-cubi.csv",ESO_PIN)
    row, = [r for r in csv.DictReader(source.decode().splitlines()) if r["obs_publisher_did"]==product]
    low,high = float(row["t_min"]),float(row["t_max"])
    date = Time((low+high)/2,format="mjd",scale="utc")
    base = root/"BKL046-SPCC-NGC1850-MUSE-registrazione-v683/registra.py"
    ns = dict(np=np,fits=fits,WCS=WCS,maximum_filter=maximum_filter,
              median_filter=median_filter,minimum_filter=minimum_filter)
    exec(compile(verified(base,ENGINE_PIN),"v683/registra.py","exec"),ns)
    ns.update(EPOCH=float(date.jyear),FIELD_PIN=pin)
    # v683 expects campo.fits. The proxy maps that one input to the indexed cutout.
    class Field:
        def __truediv__(self,name):
            if name != "campo.fits":
                raise ValueError(f"Unexpected path: {name}")
            return work/f"campo-{index}.fits"
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream):
        ns["main"](Field(), root/"BKL046-SPCC-WFC3-conteggi-v667/ngc1850-gaia-asu.tsv")
    data = json.loads(stream.getvalue())
    raw, aligned = (len(data[k]) for k in ("holdoutUncorrected","holdoutCorrected"))
    median = float(np.median([r["residualArcsec"] for r in data["holdoutCorrected"]]))
    qualified = aligned >= 30 and aligned >= 3*raw and median < .15 and data["fitMatches"] >= 2*data["strongestAlternativeFitMatches"]
    for star in data["targetDiagnostic"]:
        star["coveredAndMatched"] = (qualified and star["finitePixelsInCentralFiveByFive"] == 25
                                     and star["peakDistancesAfterArcsec"][0] <= .20)
    return dict(product=product,fieldPin=pin,mjd=[low,high],midUtc=date.isot,proposal=row["proposal_id"],
                registrationQualified=qualified,holdoutMedianArcsec=median,diagnostic=data)


if __name__=="__main__":
    sys.path.insert(0,sys.argv[3])
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.ndimage import maximum_filter,median_filter,minimum_filter
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    item = run(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[4]))
    print(json.dumps(item,indent=2,allow_nan=False))
