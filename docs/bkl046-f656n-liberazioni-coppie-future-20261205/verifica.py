"""Find announced HST F656N releases that could enable distinct-visit pairs."""
from collections import defaultdict
from datetime import datetime
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import sys

PIN = "f1052170fe1b68905dd13cb68b6270c1ab36672203784d5a4c492ef933bbc81a"
CUTOFF = datetime.fromisoformat("2026-12-05T10:00:00")


def distance(a,b):
    ra1,dec1,ra2,dec2=map(math.radians,(a["sci_ra"],a["sci_dec"],b["sci_ra"],b["sci_dec"]))
    h=math.sin((dec1-dec2)/2)**2+math.cos(dec1)*math.cos(dec2)*math.sin((ra1-ra2)/2)**2
    return 2*math.degrees(math.asin(min(1,math.sqrt(h))))*3600


def main():
    source,out=map(Path,sys.argv[1:])
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:
        raise ValueError("Frozen MAST catalogue changed")
    observations=[r for r in json.loads(raw)["results"] if r["sci_aec"]=="S" and r["sci_release_date"]]
    eligible=[r for r in observations if r["sci_actual_duration"]>=300 and "SUB" not in r["sci_aper_1234"]
              and r["scp_scan_type"] is None]
    public=lambda r:datetime.fromisoformat(r["sci_release_date"])<=CUTOFF
    def compact(row):
        return {key:row[key] for key in ("sci_data_set_name","sci_targname","sci_pep_id","sci_start_time","sci_release_date",
                                         "sci_actual_duration","sci_aper_1234")}
    pairs=[]
    by_future=defaultdict(list)
    for a,b in combinations(eligible,2):
        if public(a) and public(b):
            continue
        if a["sci_start_time"][:10]==b["sci_start_time"][:10] or a["sci_data_set_name"][:6]==b["sci_data_set_name"][:6]:
            continue
        angle=distance(a,b)
        if angle>120:
            continue
        pair=dict(identifiers=sorted([a["sci_data_set_name"],b["sci_data_set_name"]]),
                  bothRelease=max(a["sci_release_date"],b["sci_release_date"]),separationArcsec=round(angle,6),
                  bothPreviouslyRestricted=not public(a) and not public(b),
                  fields=sorted({a["sci_targname"],b["sci_targname"]}),
                  programs=sorted({a["sci_pep_id"],b["sci_pep_id"]}))
        pairs.append(pair)
        for exposure in (a,b):
            if not public(exposure):
                by_future[exposure["sci_data_set_name"]].append(pair)
    pairs.sort(key=lambda row:(row["bothRelease"],row["separationArcsec"],row["identifiers"]))
    scheduled=sorted((r for r in observations if not public(r)),key=lambda r:r["sci_release_date"])
    early=scheduled[0]
    early_candidates=by_future[early["sci_data_set_name"]]
    result=dict(schema="BKL046_F656N_ANNOUNCED_RELEASE_PAIR_SCREEN_V1",catalogueSha256=PIN,
                cutoffUtc=CUTOFF.isoformat(),restrictedScientificDatasets=len(scheduled),
                restrictedEligibleDatasets=sum(not public(r) for r in eligible),
                earliestAnnouncedDataset=compact(early),
                earliestAnnouncedDatasetPairs=sorted(early_candidates,key=lambda r:r["separationArcsec"])[:8],
                countsByMaxSeparation={str(n):sum(r["separationArcsec"]<=n for r in pairs) for n in (30,60,120)},
                earliestPairByMaxSeparation={str(n):next((r for r in pairs if r["separationArcsec"]<=n),None)
                                             for n in (30,60,120)},
                earliestPairs=pairs[:12],productAccessibilityVerified=False,photometricSupportVerified=False,
                scientificClosures=0)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,sort_keys=True,indent=2)
        f.write("\n")


if __name__=="__main__":
    main()
