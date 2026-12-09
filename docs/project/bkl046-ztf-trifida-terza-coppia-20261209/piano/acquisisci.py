"""Acquire the first complete independent pair in frozen nomination order."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.wcs import FITSFixedWarning


ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "BKL046-ZTF-Trifida-Ritagli-Estesi-20261209/recupera.py"
PIN = "51dd6a290e1f62f66362a5d9eab21255d335bbe9966d7cea1c85c0a0458d6faf"
OLD_NIGHTS = {"20250509", "20250606", "20250621", "20250714"}
VARIANTS = (
    "?center=270.675,-22.9716666667&size=18arcmin&gzip=true",
    "?center=270.675,-22.9716666667&size=1500arcsec&gzip=false",
    "?size=29arcmin&center=270.67500%2C-22.971666667&gzip=true",
    "?center=270.675,-22.971667&size=24arcmin&gzip=false",
    "?center=270.67500%2C-22.971666667&size=31arcmin&gzip=true",
    "?center=270.675,-22.9716666667&size=1700arcsec&gzip=true",
)


def main(target):
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    if sha256(KIT.read_bytes()).hexdigest() != PIN:
        raise ValueError("Frozen fetcher differs")
    engine = runpy.run_path(str(KIT))
    plan = engine["pin"](engine["PREVIOUS"] / "piano.json", engine["PLAN_PIN"])
    pairs = plan["nominatedPairs"]
    nights = {stamp[:8] for pair in pairs for stamp in pair}
    if len(pairs) != 3 or len(nights) != 6 or nights & OLD_NIGHTS:
        raise ValueError("Independent nomination differs")
    target.mkdir()
    fetch = engine["fetch"]
    fetch.__globals__["VARIANTS"] = VARIANTS
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(fetch, target, stamp, role)
                for pair in pairs for stamp in pair for role in ("sciimg", "mskimg")]
        rows = [job.result() for job in jobs]
    qualified = []
    for pair in pairs:
        subset = [row for row in rows if row["stamp"] in pair and "sha256" in row]
        if len(subset) == 4:
            if any(len({row["geometry"]["observation"] for row in subset if row["stamp"] == stamp}) != 1
                   for stamp in pair):
                raise ValueError("Observation identity differs between science and mask")
            qualified.append(pair)
    return {"schema": "BKL046_TRIFID_THIRD_PAIR_ACQUISITION_V1", "fetcherSha256": PIN,
            "originalNominationSha256": engine["PLAN_PIN"], "plannedPairs": pairs, "products": rows,
            "firstComplete": qualified[0] if qualified else None, "completePairs": qualified,
            "usedPhotometryForSelection": False, "nativeExecutions": 0}


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, allow_nan=False))