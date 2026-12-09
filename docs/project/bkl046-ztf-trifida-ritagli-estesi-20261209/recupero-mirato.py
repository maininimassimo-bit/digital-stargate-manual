"""Retry only the missing products for the already nominated archived pair."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.wcs import FITSFixedWarning


HERE = Path(__file__).resolve().parent
ENGINE = "51dd6a290e1f62f66362a5d9eab21255d335bbe9966d7cea1c85c0a0458d6faf"
INPUT = "a67a6e81b673b8e212873cfc0df711b84caa39b1f506330371ff1771568a5bd3"
VARIANTS = (
    "?center=270.675%2C-22.9716666667&size=0.3333333deg&gzip=false",
    "?center=270.67500%2C-22.971666667&size=20arcmin&gzip=true",
    "?center=270.675,-22.9716666667&size=22arcmin&gzip=false",
    "?center=270.675,-22.9716666667&size=24arcmin&gzip=true",
    "?center=270.675,-22.9716666667&size=35arcmin&gzip=true",
    "?center=270.67500%2C-22.971666667&size=0.4deg&gzip=true",
)


def main(target):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    code=HERE/"recupera.py"
    if sha256(code.read_bytes()).hexdigest()!=ENGINE:
        raise ValueError("Recovery engine differs")
    api=runpy.run_path(str(code))
    receipt=api["pin"](HERE/"acquisizione.json",INPUT)
    wanted=receipt["plannedPairs"][0]
    pending=[(row["stamp"],row["role"]) for row in receipt["products"] if row["stamp"] in wanted and "sha256" not in row]
    if pending!=[("20250621314560","sciimg"),("20250714291632","mskimg")]:
        raise ValueError("Pending scope differs")
    target.mkdir()
    api["fetch"].__globals__["VARIANTS"]=VARIANTS
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(api["fetch"],target,stamp,role) for stamp,role in pending]
        result=[job.result() for job in jobs]
    accepted=[row for row in receipt["products"] if row["stamp"] in wanted and "sha256" in row]
    accepted.extend(row for row in result if "sha256" in row)
    pair_ready=len(accepted)==4
    if pair_ready and any(len({row["geometry"]["observation"] for row in accepted if row["stamp"]==stamp})!=1 for stamp in wanted):
        raise ValueError("Science image and mask observation differs")
    return dict(schema="BKL046_ZTF_TRIFID_WIDER_FOOTPRINT_TARGETED_RECOVERY_V1",firstReceiptSha256=INPUT,
                pair=wanted,products=result,complete=pair_ready,accepted=accepted)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
