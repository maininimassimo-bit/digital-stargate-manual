"""Find public WFC3/UVIS science pointings with all three narrowband filters."""
import argparse
from collections import defaultdict
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import re
from urllib.request import Request, urlopen


PLAN_SHA = "e39cc16895f37136dcc545c1512d91eca780ddf2e68a0fd47a032d0accb0d1df"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def query_filter(filter_name, plan, args):
    query = dict(conditions=[dict(sci_instrument_config=plan["instrument"]),
                             dict(sci_spec_1234=filter_name), dict(sci_aec=plan["aec"])],
                 select_cols=["sci_data_set_name", "sci_spec_1234", "sci_instrume",
                              "sci_instrument_config", "sci_aec", "sci_targname", "sci_pep_id",
                              "sci_ra", "sci_dec", "sci_release_date", "sci_start_time",
                              "sci_actual_duration", "sci_aper_1234", "scp_scan_type"],
                 limit=plan["limitPerFilter"])
    request = (json.dumps(query, indent=2) + "\n").encode()
    q = args.directory / f"{filter_name}-request.json"
    r = args.directory / f"{filter_name}-response.json"
    if args.capture:
        req = Request(plan["api"], data=request, headers={"Content-Type": "application/json",
                                                          "Accept": "application/json"})
        with urlopen(req, timeout=30) as resp:
            if resp.geturl() != plan["api"]:
                raise ValueError("Unexpected MAST redirect")
            raw = resp.read(8_000_001)
    else:
        if q.read_bytes() != request:
            raise ValueError("Archived API query differs")
        raw = r.read_bytes()
    if len(raw) > 8_000_000:
        raise ValueError("Response exceeds byte cap")
    report = json.loads(raw)
    rows = report["results"]
    if len(rows) != report["totalResults"] or len(rows) >= query["limit"]:
        raise ValueError(f"{filter_name}: incomplete catalogue result")
    ids = set()
    eligible = []
    release_cutoff = date.fromisoformat(plan["publicBefore"])
    for row in rows:
        identity = row["sci_data_set_name"].strip().upper()
        if (row["sci_instrument_config"].strip() != plan["instrument"] or
                row["sci_spec_1234"].strip() != filter_name or row["sci_aec"].strip() != plan["aec"] or
                not re.fullmatch(r"I[A-Z0-9]{8}", identity) or identity in ids):
            raise ValueError(f"Unexpected or duplicate row for {filter_name}: {identity}")
        ids.add(identity)
        released = row["sci_release_date"]
        if not released or date.fromisoformat(released[:10]) >= release_cutoff:
            continue
        ra, dec, duration = (row[k] for k in ("sci_ra", "sci_dec", "sci_actual_duration"))
        if any(value is None or not math.isfinite(float(value)) for value in (ra, dec, duration)):
            continue
        if not 0 <= ra < 360 or not -90 <= dec <= 90 or duration <= 0:
            continue
        eligible.append(dict(dataset=identity, proposal=row["sci_pep_id"], name=row["sci_targname"],
                             ra=ra, dec=dec, seconds=duration, start=row["sci_start_time"],
                             aperture=row["sci_aper_1234"], scan=row["scp_scan_type"]))
    if args.capture:
        with q.open("xb") as file:
            file.write(request)
        with r.open("xb") as file:
            file.write(raw)
    return eligible, dict(filter=filter_name, apiRows=len(rows), eligibleRows=len(eligible),
                          requestSha256=digest(request), responseSha256=digest(raw))


def distance_arcsec(a, b):
    ra1, ra2, dec1, dec2 = map(math.radians, [a["ra"], b["ra"], a["dec"], b["dec"]])
    value = math.sin((dec1-dec2)/2)**2 + math.cos(dec1)*math.cos(dec2)*math.sin((ra1-ra2)/2)**2
    return 3600*math.degrees(2*math.asin(math.sqrt(max(0, min(1, value)))))


def run(args):
    raw = (args.directory / "protocollo.json").read_bytes()
    if digest(raw) != PLAN_SHA:
        raise ValueError("Protocol SHA mismatch")
    plan = json.loads(raw)
    covers = defaultdict(lambda: defaultdict(list))
    receipts = []
    for filter_name in plan["filters"]:
        rows, receipt = query_filter(filter_name, plan, args)
        receipts.append(receipt)
        for row in rows:
            covers[row["proposal"]][filter_name].append(row)
    tolerance = plan["matchCenterToleranceArcsec"]
    fields = []
    for proposal, filters in covers.items():
        if filters.keys() != set(plan["filters"]):
            continue
        slots = defaultdict(list)
        for anchor in filters["F656N"]:
            matches = {}
            for name in ("F502N", "F673N"):
                nearest = sorted(
                    ((distance_arcsec(anchor, other), other) for other in filters[name]),
                    key=lambda pair: (pair[0], pair[1]["dataset"]),
                )
                matches[name] = [dict(distanceArcsec=dist, **other) for dist, other in nearest if dist <= tolerance]
            if all(matches.values()):
                slots[anchor["name"]].append(dict(anchor=anchor, neighbors=matches))
        for name, candidates in slots.items():
            first = min(candidates, key=lambda x: (
                int(not x["anchor"]["dataset"].endswith("Q")),
                max(x["neighbors"][f][0]["distanceArcsec"] for f in ("F502N", "F673N")),
                x["anchor"]["seconds"], x["anchor"]["dataset"],
            ))
            fields.append(dict(proposal=proposal, name=name, matchedF656N=len(candidates),
                               firstByHeuristic=first, candidateAnchors=candidates))
    fields.sort(key=lambda f: (f["proposal"], f["name"]))
    return dict(schema=plan["schema"], planSha256=PLAN_SHA,
                filterReceipt=receipts, matchedProposals=len({f["proposal"] for f in fields}),
                matchedProposalTargetGroups=len(fields), fields=fields,
                measuredFootprintOverlap=False, measuredStarCounts=False, scientificClosures=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--capture", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(args), indent=2, allow_nan=False))