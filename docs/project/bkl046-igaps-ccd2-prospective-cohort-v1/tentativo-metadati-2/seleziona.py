"""Select a new, night- and run-disjoint cohort entirely from IGAPS metadata."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,sys.argv.pop(1))
from astropy.coordinates import SkyCoord
from astropy.io import fits
import numpy as np

PLAN = "096766b94b085ff876f050758021d2793dcd374e1213f0f93b6a841e4653c6ef"
FIELD = re.compile(r"([0-9]{4})(o?)_([a-z]{3})([0-9]{4})")
CCDS = {1,2,3,4}


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Bad pin for {path.name}")
    return raw


def distance(a, b):
    return float(a.separation(b).deg)


def select(ordered, chosen, candidates, separation):
    if not ordered:
        return chosen
    slot, *remaining = ordered
    for pair in candidates[slot]:
        if any(pair["family"] == prior["family"] or pair["night"] == prior["night"]
               or not set(pair["runs"]).isdisjoint(prior["runs"])
               or distance(pair["center"],prior["center"]) < separation for prior in chosen.values()):
            continue
        result = select(remaining,{**chosen,slot:pair},candidates,separation)
        if result is not None:
            return result
    return None


def main(plan_path,index,old03,old13,out):
    plan = json.loads(read(plan_path,PLAN))
    read(index,plan["acquisitionIndexSha256"])
    history = []
    for file, key in ((old03,"original2003CohortSha256"),(old13,"training2013CohortSha256")):
        history.extend(json.loads(read(file,plan[key]))["fields"])
    banned_families = set(plan["excludedFieldFamilies"]) | {row["family"] for row in history}
    banned_nights = {row["night"] for row in history}
    banned_runs = {run for row in history for run in row["runs"]}
    history_centers = [SkyCoord(*row["galacticCenter"],unit="deg",frame="galactic") for row in history]
    groups = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))
    with fits.open(index,memmap=False) as hdus:
        table = hdus[1].data
        valid = (table["band"]=="r_i") & table["uni_cal"] & np.isin(table["qcgrade"],["A","A+","A++","B"])
        valid &= (table["seeing"] <= 2) & (table["exptime"] >= 8) & (table["exptime"] <= 12)
        valid &= np.char.str_len(table["confmap"]) > 3
        rows = table[valid].copy()
    for row in rows:
        match = FIELD.fullmatch(row["fieldid"].strip())
        if not match:
            continue
        family, offset, month, year = match.groups()
        run, ccd = int(row["run"]), int(row["ccd"])
        night = row["utstart"][:10]
        if (int(year) != plan["targetEpoch"] or family in banned_families or run in banned_runs
                or night in banned_nights or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",night)):
            continue
        cells = groups[(family,month,night)][bool(offset)][run]
        if ccd in cells:
            raise ValueError("Metadata repeats a run/CCD")
        cells[ccd] = row
    candidates = defaultdict(list)
    separation = plan["minCenterSeparationDegrees"]
    slots = plan["longitudeSlots"]
    for (family,month,night), values in groups.items():
        for a,left in values.get(False,{}).items():
            for b,right in values.get(True,{}).items():
                if a==b or set(left)!=CCDS or set(right)!=CCDS:
                    continue
                pair = [*left.values(),*right.values()]
                sky = SkyCoord([float(row["ra"]) for row in pair],
                               [float(row["dec"]) for row in pair],unit="deg").galactic
                lon, lat = float(np.mean(sky.l.deg)), float(np.mean(sky.b.deg))
                nearby = [slot for slot in slots if abs(slot-lon) <= plan["maxSlotDistanceDegrees"]]
                if not nearby or abs(lat)>4 or abs(lon-136.7)<5:
                    continue
                center = SkyCoord(lon,lat,unit="deg",frame="galactic")
                if any(distance(center,previous)<separation for previous in history_centers):
                    continue
                files = [dict(run=int(row["run"]),ccd=int(row["ccd"]),field=row["fieldid"].strip(),
                              utc=row["utstart"].strip(),grade=row["qcgrade"].strip(),
                              exposureSeconds=float(row["exptime"]),seeingArcsec=float(row["seeing"]),
                              url=row["url"].strip(),confmap=row["confmap"].strip(),
                              bbox=[float(row[k]) for k in ("ra_min","ra_max","dec_min","dec_max")])
                         for row in sorted(pair,key=lambda r:(int(r["run"]),int(r["ccd"])))]
                for slot in nearby:
                    candidates[slot].append(dict(family=family,month=month,night=night,runs=[a,b],
                        galacticCenter=[lon,lat],center=center,files=files,status="FROZEN"))
    for slot, choices in candidates.items():
        choices.sort(key=lambda row:(abs(row["galacticCenter"][0]-slot),row["family"],row["night"],row["runs"]))
    counts = {slot:len(candidates[slot]) for slot in slots}
    print(counts,flush=True)
    order = sorted(slots,key=lambda slot:(counts[slot],slot))
    chosen = select(order,{},candidates,separation)
    if chosen is None:
        raise ValueError("No complete cohort satisfies the frozen disjointness rules.")
    fields = [dict(longitudeSlot=slot,**{k:v for k,v in chosen[slot].items() if k!="center"}) for slot in slots]
    assert len({f["night"] for f in fields})==8 and len({run for f in fields for run in f["runs"]})==16
    report = dict(schema="BKL046_IGAPS_CCD2_FROZEN_COHORT_V1",planSha256=PLAN,
                  candidateCounts=counts,fields=fields,pixelArraysRead=0,scientificClosure=False)
    data = (json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with out.open("xb") as stream:
        stream.write(data)
    assert out.read_bytes()==data
    print(sha256(data).hexdigest())
    print([(f["longitudeSlot"],f["family"],f["night"],f["runs"]) for f in fields])


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
