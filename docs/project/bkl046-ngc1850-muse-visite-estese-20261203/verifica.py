"""Apply the unchanged v686 registration to newly frozen SODA visits."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

archive, work, runtime, support = map(Path, sys.argv[1:])
sys.path[:0] = [str(runtime), str(support)]
import numpy as np
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import FITSFixedWarning, WCS
from scipy.ndimage import maximum_filter, median_filter, minimum_filter

warnings.filterwarnings("ignore", category=FITSFixedWarning)

def read(path, pin=None):
    raw = path.read_bytes()
    if pin is not None and sha256(raw).hexdigest() != pin:
        raise ValueError(f"Different pinned source: {path.name}")
    return raw

base = archive / "BKL046-SPCC-NGC1850-MUSE-epoche-v686"
engine = base / "verifica-epoche.py"
engine_pin = "6d0b3bd7f20b9e719f81a9645d4615e1c8201cf74426897ed13a9e688cdfca36"
read(engine, engine_pin)
api = runpy.run_path(str(engine))
run = api["run"]
run.__globals__.update(np=np, fits=fits, WCS=WCS, Time=Time, maximum_filter=maximum_filter,
                       median_filter=median_filter, minimum_filter=minimum_filter)
protocol_pin = "ec0b23356382e2e8b2555165adc1bf2f0281b6e200cb624f911bac4e126f457d"
protocol = json.loads(read(work / "protocollo.json", protocol_pin))
manifest = read(work / "acquisizione.json")
acquired = json.loads(manifest)
rows = []
first, second = "4661271076597871488", "4661271072268077952"
for index, (candidate, actual) in enumerate(zip(protocol["data"], acquired, strict=True), 1):
    if actual["product"] != candidate["product"] or actual["index"] != index:
        raise ValueError("Acquisition ID does not match protocol")
    if actual["status"] != "VALID_FITS_ENVELOPE":
        rows.append(dict(product=candidate["product"], status="ACQUISITION_FAILED"))
        continue
    file = work / f"campo-{index}.fits"
    if file.name != actual["file"] or file.stat().st_size != actual["bytes"]:
        raise ValueError("Unexpected cutout path or size")
    header = fits.getheader(file)
    mjd = float(header["MJD-OBS"])
    low, high = candidate["mjd"]
    if header["INSTRUME"] != "MUSE" or not low - 1e-4 <= mjd <= high + 1e-4:
        raise ValueError(f"Unexpected exposure identity for {file.name}")
    run.__globals__["PRODUCTS"] = [(None,None)] * (index - 1) + [
        (candidate["product"].removeprefix("ivo://eso.org/ID?ADP."), actual["sha256"])
    ]
    try:
        detail = run(archive, work, index)
    except ValueError as exc:
        # Empty holdout can produce NaN in the original reporter. That cannot qualify the field.
        if str(exc) != "Out of range float values are not JSON compliant: nan":
            raise
        rows.append(dict(product=candidate["product"], status="ORIGINAL_REGISTRATION_NO_FINITE_RESULT"))
        continue
    if detail["mjd"] != candidate["mjd"]:
        raise ValueError("Observation window differs from protocol")
    stars = {star["sourceId"]:star for star in detail["diagnostic"]["targetDiagnostic"]}
    both = all(stars.get(key, {}).get("coveredAndMatched", False) for key in (first, second))
    rows.append(dict(product=detail["product"], status="MEASURED", mjd=detail["mjd"],
                     midUtc=detail["midUtc"], registrationQualified=detail["registrationQualified"],
                     holdoutMedianArcsec=detail["holdoutMedianArcsec"],
                     holdoutMatches=len(detail["diagnostic"]["holdoutCorrected"]),
                     holdoutUncorrected=len(detail["diagnostic"]["holdoutUncorrected"]),
                     targets=stars, pairCoveredAndMatched=both))

result = dict(schema="BKL046_NGC1850_MUSE_EXTENDED_EPOCHS_RESULT_V1", protocolSha256=protocol_pin,
              manifestSha256=sha256(manifest).hexdigest(), registrationCodeSha256=engine_pin,
              requested=len(rows), acquired=sum(a["status"] == "VALID_FITS_ENVELOPE" for a in acquired),
              registered=sum(r.get("registrationQualified", False) for r in rows),
              newPairCoverage=sum(r.get("pairCoveredAndMatched", False) for r in rows),
              rows=rows, spectralPairRatiosMeasured=0, nativeExecutions=0, scientificClosures=0)
print(json.dumps(result, indent=2, allow_nan=False))