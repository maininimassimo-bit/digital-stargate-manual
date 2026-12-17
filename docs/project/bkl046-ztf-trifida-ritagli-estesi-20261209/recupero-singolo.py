"""Recover the one remaining science image for the selected pair, with a bounded query set."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.wcs import FITSFixedWarning


HERE = Path(__file__).resolve().parent
ENGINE = "51dd6a290e1f62f66362a5d9eab21255d335bbe9966d7cea1c85c0a0458d6faf"
INPUT = "77cd40aebb539a77cd4e2f70f2752a95d56a38794d7d9afe3d83525222659601"
VARIANTS = (
    "?center=270.675,-22.9716666667&size=18arcmin&gzip=true",
    "?center=270.675,-22.9716666667&size=1500arcsec&gzip=false",
    "?size=29arcmin&center=270.67500%2C-22.971666667&gzip=true",
    "?center=270.675,-22.971667&size=24arcmin&gzip=false",
    "?center=270.67500%2C-22.971666667&size=31arcmin&gzip=true",
    "?center=270.675,-22.9716666667&size=1700arcsec&gzip=true",
)


def main(target):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    code=HERE/"recupera.py"
    if sha256(code.read_bytes()).hexdigest()!=ENGINE:
        raise ValueError("Recovery engine differs")
    api=runpy.run_path(str(code))
    receipt=api["pin"](HERE/"recupero-mirato.json",INPUT)
    pending=[(row["stamp"],row["role"]) for row in receipt["products"] if "sha256" not in row]
    if pending!=[("20250621314560","sciimg")] or len(receipt["accepted"])!=3:
        raise ValueError("Remaining scope differs")
    target.mkdir()
    api["fetch"].__globals__["VARIANTS"]=VARIANTS
    result=api["fetch"](target,*pending[0])
    accepted=list(receipt["accepted"])
    if "sha256" in result:
        accepted.append(result)
        if any(len({row["geometry"]["observation"] for row in accepted if row["stamp"]==stamp})!=1 for stamp in receipt["pair"]):
            raise ValueError("Science image and mask observation differs")
    return dict(schema="BKL046_ZTF_TRIFID_WIDER_FOOTPRINT_LAST_PRODUCT_V1",secondReceiptSha256=INPUT,
                pair=receipt["pair"],product=result,complete=len(accepted)==4,accepted=accepted)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
