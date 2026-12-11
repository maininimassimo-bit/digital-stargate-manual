"""Capture input metadata when strict acquisition refuses a product."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.io.fits import getheader
from astropy.time import Time
from astropy.wcs import FITSFixedWarning


def main(root):
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    frozen = runpy.run_path(str(root / "acquisisci.py"))
    kit = frozen["KIT"]
    if sha256(kit.read_bytes()).hexdigest() != frozen["PIN"]:
        raise ValueError("Frozen fetcher differs")
    engine = runpy.run_path(str(kit))
    pairs = engine["pin"](engine["PREVIOUS"] / "piano.json", engine["PLAN_PIN"])["nominatedPairs"]
    target = root / "fits-diagnosi"
    target.mkdir()
    fetch, check = engine["fetch"], engine["check"]
    observations = {}

    def record(raw, stamp, stem, role):
        try:
            return check(raw, stamp, stem, role)
        except (ValueError, KeyError) as error:
            hdr = getheader(BytesIO(raw))
            day = f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}"
            expected = Time(day, scale="utc").jd + int(stamp[8:]) / 1e6
            observations[(stamp, role)] = {"error": str(error),
                "fields": {name: hdr.get(name) for name in
                           ("FILENAME", "FIELDID", "CCD_ID", "QID", "FILTER", "EXPTIME", "OBSJD", "INFOBITS", "BITPIX")},
                "obsJdExpected": expected, "sha256RejectedResponse": sha256(raw).hexdigest()}
            raise

    fetch.__globals__.update(check=record, VARIANTS=frozen["VARIANTS"])

    def attempt(stamp, role):
        try:
            return fetch(target, stamp, role)
        except (ValueError, KeyError) as error:
            return {"stamp": stamp, "role": role, "error": str(error),
                    "rejectedMetadata": observations.get((stamp, role))}

    with ThreadPoolExecutor(max_workers=4) as executor:
        tasks = [executor.submit(attempt, stamp, role)
                 for pair in pairs for stamp in pair for role in ("sciimg", "mskimg")]
        rows = [task.result() for task in tasks]
    complete = []
    for pair in pairs:
        subset = [row for row in rows if row["stamp"] in pair and "sha256" in row]
        if len(subset) == 4 and all(len({row["geometry"]["observation"] for row in subset
                                       if row["stamp"] == stamp}) == 1 for stamp in pair):
            complete.append(pair)
    return {"schema": "BKL046_TRIFID_THIRD_PAIR_STRICT_METADATA_DIAGNOSIS_V1",
            "products": rows, "qualifiedPairs": complete, "nativeExecutions": 0}


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, allow_nan=False))