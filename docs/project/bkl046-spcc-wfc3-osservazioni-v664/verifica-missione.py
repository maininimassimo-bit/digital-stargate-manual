"""Capture/replay the official MAST HST Mission Search on the frozen nine targets."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen


URL = "https://mast.stsci.edu/search/hst/api/v0.1/search"
IDENTITY_SHA = "ee55510c7fb93e046ec28bedb725a82f2cfa8b39545887a0f94e9e8c39122b35"
INGRESS_SHA = "77886a9db548ee8c532c32037ed1ff26477623cec98459c767b585c96822ed8e"
FILTERS = frozenset({"F502N", "F656N", "F673N"})


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return json.loads(raw)


def coordinate_key(text):
    ra, dec = map(float, text.split())
    return f"{ra:.5f} {dec:.5f}"


def run(args):
    targets = read(args.ingress, INGRESS_SHA)["targets"]
    ids = {x["sourceId"]: x["target"] for x in targets}
    positions = {}
    for item in read(args.identity, IDENTITY_SHA)["candidates"]:
        source = item["gaiaDr3SourceId"]
        if source not in ids:
            continue
        fields = item["dr3Main"]["fields"]
        if not item["identityConfirmed"] or fields["Source"] != source or ids[source] != item["target"]:
            raise ValueError("Gaia identity differs")
        location = f'{fields["RAJ2000"]} {fields["DEJ2000"]}'
        key = coordinate_key(location)
        if key in positions:
            raise ValueError("Duplicate search position")
        positions[key] = (location, source, item["target"])
    if len(positions) != 9 or {source for _, source, _ in positions.values()} != ids.keys():
        raise ValueError("Incomplete cohort")
    limit = 1000
    query = dict(target=[location for location, _, _ in positions.values()],
                 radius=360, radius_units="arcseconds", limit=limit)
    payload = (json.dumps(query, indent=2) + "\n").encode()
    request_file = args.directory / "mission-request.json"
    response_file = args.directory / "mission-response.json"
    if args.capture:
        req = Request(URL, data=payload, headers={"Content-Type": "application/json",
                                                  "Accept": "application/json"})
        with urlopen(req, timeout=30) as resp:
            if resp.geturl() != URL:
                raise ValueError("Unexpected MAST redirect")
            raw = resp.read(5_000_001)
    else:
        if request_file.read_bytes() != payload:
            raise ValueError("Saved query differs")
        raw = response_file.read_bytes()
    if len(raw) > 5_000_000:
        raise ValueError("Unexpected MAST response size")
    response = json.loads(raw)
    rows = response["results"]
    if len(rows) != response["totalResults"] or len(rows) >= limit:
        raise ValueError("Mission Search result is truncated")
    result = {key: dict(target=target, sourceId=source, searchPosition=location,
                       rows=0, matchedStisRows=0, wfc3Rows=0, wfc3NarrowCandidates=[])
              for key, (location, source, target) in positions.items()}
    for row in rows:
        key = coordinate_key(row["search_pos"])
        if key not in result:
            raise ValueError("Unexpected response position")
        dest = result[key]
        sep = float(row["ang_sep"]) * 3600
        if not 0 <= sep <= 360.001:
            raise ValueError("Row falls outside the query cone")
        dest["rows"] += 1
        instrument = str(row["sci_instrume"]).strip().upper()
        name = str(row["sci_targname"]).replace(" ", "").upper()
        if instrument.startswith("STIS") and name == dest["target"]:
            dest["matchedStisRows"] += 1
        if "WFC3" not in instrument:
            continue
        dest["wfc3Rows"] += 1
        filters = sorted(FILTERS & set(re.split(r"[^A-Z0-9]+", str(row["sci_spec_1234"]).upper())))
        if filters:
            dest["wfc3NarrowCandidates"].append(dict(
                dataset=row["sci_data_set_name"], program=row["sci_pep_id"], instrument=instrument,
                filters=filters, centerDistanceArcsec=sep, durationSec=row["sci_actual_duration"],
                targetName=row["sci_targname"],
            ))
    summaries = list(result.values())
    if not all(item["matchedStisRows"] > 0 for item in summaries):
        raise ValueError("A target lacks its known STIS observation as positive control")
    if args.capture:
        with request_file.open("xb") as file:
            file.write(payload)
        with response_file.open("xb") as file:
            file.write(raw)
    return dict(
        schema="BKL046-NGSL-WFC3-mission-search-v664", endpoint=URL, coneRadiusArcsec=360,
        sourceCount=len(summaries), hstRows=len(rows),
        sameNameStisRows=sum(r["matchedStisRows"] for r in summaries),
        wfc3Rows=sum(r["wfc3Rows"] for r in summaries),
        wfc3NarrowCandidates=sum(len(r["wfc3NarrowCandidates"]) for r in summaries),
        requestSha256=sha256(payload).hexdigest(), responseSha256=sha256(raw).hexdigest(),
        selectedFilters=sorted(FILTERS), targets=summaries, observedCountsValidated=False,
        scientificClosures=0,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("identity", "ingress", "directory"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--capture", action="store_true")
    print(json.dumps(run(parser.parse_args()), indent=2, allow_nan=False))