"""Join the archived NGSL v573 eligible cohort to HST Mission Search observations."""
import argparse
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen
from zipfile import ZipFile


URL = "https://mast.stsci.edu/search/hst/api/v0.1/search"
COHORT_CODE_SHA = "ec3d2b21d429e99b32d3bab764474c862dc25243b7d4c752a7c81f96b96620af"
COHORT_RESULT_SHA = "8a19aa293f5e39a5defec52971ac957355c2b9eeed13194c5e7bcdca02c92150"
FITS_ARCHIVE_SHA = "cd516e610666148956534ce321acfeb1f2e4d77932103152373956ef814aac47"
FILTERS = frozenset({"F502N", "F656N", "F673N"})


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, expected):
    data = path.read_bytes()
    if sha(data) != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def key(text):
    return tuple(round(float(v), 5) for v in text.split())


def clean_label(label):
    return re.sub(r"[^A-Z0-9]+", "", str(label).upper())


def recover_cohort(folder, site):
    """Reuse the pinned v573 selection logic and capture the groups before subsampling."""
    path = folder / "verifica.py"
    source = read(path, COHORT_CODE_SHA)
    expected = json.loads(read(folder / "riscontro.json", COHORT_RESULT_SHA))
    scope = {"__file__": str(path), "__name__": "frozen_ngsl"}
    old_args = sys.argv
    out = io.StringIO()
    try:
        sys.argv = [str(path), str(site)]
        with redirect_stdout(out):
            exec(compile(source, str(path), "exec"), scope)
    finally:
        sys.argv = old_args
    observed = json.loads(out.getvalue())
    if observed != expected:
        raise ValueError("Frozen cohort could not be reproduced")
    cohort = [r for group in scope["eligible_color"].values() for r in group]
    if len(cohort) != 141 or len({r["gaiaEdr3SourceId"] for r in cohort}) != len(cohort):
        raise ValueError(f"Unexpected eligible cohort size: {len(cohort)}")
    output = []
    with ZipFile(io.BytesIO(read(folder / "ngsl-v2.zip", FITS_ARCHIVE_SHA))) as z:
        for record in cohort:
            raw = z.read(record["member"])
            if sha(raw) != record["hstSha256"]:
                raise ValueError("STIS member mismatch")
            with fits.open(io.BytesIO(raw), memmap=False) as image:
                head = image[0].header
                ra, dec = float(head["RA"]), float(head["DEC"])
                if head["EQUINOX"] != 2000.0 or not 0 <= ra < 360 or not -90 <= dec <= 90:
                    raise ValueError("Invalid STIS position")
            output.append(dict(sourceId=record["gaiaEdr3SourceId"], hip=record["hip"],
                               name=record["target"], stisMember=record["member"],
                               target=f"{ra:.5f} {dec:.5f}"))
    if len({key(r["target"]) for r in output}) != len(output):
        raise ValueError("Duplicate STIS position")
    return output


def rows_for(batch, index, directory, capture):
    params = dict(target=[r["target"] for r in batch], radius=360, radius_units="arcseconds",
                  limit=2500)
    payload = (json.dumps(params, indent=2) + "\n").encode()
    query = directory / f"mission-{index:02d}-request.json"
    result = directory / f"mission-{index:02d}-response.json"
    new = capture and not (query.exists() and result.exists())
    if new:
        req = Request(URL, data=payload, headers={"Content-Type": "application/json",
                                                  "Accept": "application/json"})
        with urlopen(req, timeout=30) as resp:
            if resp.geturl() != URL:
                raise ValueError("Unexpected MAST redirect")
            raw = resp.read(8_000_001)
    else:
        if query.read_bytes() != payload:
            raise ValueError("Request differs")
        raw = result.read_bytes()
    if len(raw) > 8_000_000:
        raise ValueError("Response exceeds byte cap")
    data = json.loads(raw)
    rows = data["results"]
    if len(rows) != data["totalResults"] or len(rows) >= params["limit"]:
        raise ValueError(f"Batch incomplete: {index}")
    valid_positions = {key(r["target"]) for r in batch}
    for row in rows:
        if key(row["search_pos"]) not in valid_positions or not 0 <= float(row["ang_sep"]) <= 0.100001:
            raise ValueError("Row falls outside requested region")
    if new:
        with query.open("xb") as file:
            file.write(payload)
        with result.open("xb") as file:
            file.write(raw)
    return rows, dict(batch=index, positions=len(batch), completeRows=len(rows),
                      requestSha256=sha(payload), responseSha256=sha(raw))


def analyze(args):
    targets = recover_cohort(args.ngsl, args.site)
    by_pos = {key(t["target"]):t for t in targets}
    with_stis, with_wfc3 = set(), set()
    observations = []
    receipts = []
    count = 0
    for index, start in enumerate(range(0, len(targets), 15), 1):
        rows, receipt = rows_for(targets[start:start+15], index, args.directory, args.capture)
        receipts.append(receipt)
        count += len(rows)
        for row in rows:
            location = key(row["search_pos"])
            entry = by_pos[location]
            instrument = str(row["sci_instrume"]).strip().upper()
            label = str(row["sci_targname"])
            if instrument.startswith("STIS") and clean_label(label) == clean_label(entry["name"]):
                with_stis.add(location)
            if "WFC3" not in instrument:
                continue
            with_wfc3.add(location)
            filters = sorted(FILTERS & set(re.split(r"[^A-Z0-9]+", str(row["sci_spec_1234"]).upper())))
            if not filters:
                continue
            observations.append(dict(
                **entry, dataset=row["sci_data_set_name"], program=row["sci_pep_id"],
                filters=filters, centerDistanceArcsec=3600*float(row["ang_sep"]),
                durationSec=row["sci_actual_duration"], observationTarget=label,
                aperture=row["sci_aper_1234"], observationTime=row["sci_start_time"],
            ))
    observations.sort(key=lambda row: (row["centerDistanceArcsec"], row["dataset"], row["sourceId"]))
    return dict(schema="BKL046-NGSL-WFC3-expanded-search-v665", endpoint=URL, coneRadiusArcsec=360,
                sourceCount=len(targets), targetsWithMatchedStisName=len(with_stis),
                targetsWithAnyWfc3=len(with_wfc3), hstRows=count,
                candidates=observations, candidateTargetCount=len({x["sourceId"] for x in observations}),
                batches=receipts, footprintValidated=False, dr3XpAvailabilityRevalidated=False,
                scientificClosures=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("ngsl", "site", "directory"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--capture", action="store_true")
    args = parser.parse_args()
    sys.path.insert(0, str(args.site.resolve()))
    from astropy.io import fits
    print(json.dumps(analyze(args), indent=2, allow_nan=False))