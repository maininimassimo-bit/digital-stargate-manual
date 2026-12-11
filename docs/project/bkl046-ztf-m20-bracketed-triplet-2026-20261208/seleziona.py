import csv
from collections import Counter
import hashlib
from io import StringIO
from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy import units as u
from astropy.coordinates import AltAz, EarthLocation, SkyCoord, get_body
from astropy.time import Time
from astropy.utils import iers

PINS={
    "storico.csv":"d45bb3257b8a0bfe9319b5735e19a34db540936f62a2a4f2a2873d91d4e4d73f",
    "recente.csv":"af02a22e9c72a745a5878af9e8c466f7fb6959ce8a31a0dfe65a691f0adc1e78",
    "esclusioni-lunari-2019.json":"8cc07cef9ed8a4844d37f47549f3ca17523c31e792b939ad69dbf0c7f8dd3ce6",
    "esclusioni-buie-2019.json":"956467fbbe1a1ac94c7bb020037b52c66c4c3d1e3a5883a2903df2651570329f",
}


def pinned(root,name):
    raw=(root/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(name)
    return raw


def main(root,output):
    prior=json.loads(pinned(root,"esclusioni-lunari-2019.json"))
    controls=json.loads(pinned(root,"esclusioni-buie-2019.json"))
    excluded={p[k]["ref"][:8] for p in prior["strict"]+prior["secondary"] for k in ("bright","dark")}
    excluded.update(p[k]["ref"][:8] for p in controls["pairs"] for k in ("earlier","later"))
    rows=[]
    for name in ("storico.csv","recente.csv"):
        rows.extend(csv.DictReader(StringIO(pinned(root,name).decode("utf-8-sig"))))
    if len({r["filefracday"] for r in rows})!=len(rows):
        raise ValueError("metadata ids")
    metadata_rows=len(rows)
    rows=[r for r in rows if r["filefracday"][:8] not in excluded
          and r["ipac_pub_date"] and r["ipac_pub_date"][:10] <= "2026-12-08"]
    iers.conf.auto_download=False
    site=EarthLocation.from_geodetic(-116.863*u.deg,33.356*u.deg,1706*u.m)
    when=Time([float(r["obsjd"]) for r in rows],format="jd",scale="utc")
    when+=np.array([float(r["exptime"]) for r in rows])*.5*u.s
    frame=AltAz(obstime=when,location=site,pressure=0*u.hPa)
    target=SkyCoord(270.675*u.deg,-22.9716666667*u.deg).transform_to(frame)
    moon=get_body("moon",when,site,ephemeris="builtin").transform_to(frame)
    sun=get_body("sun",when,site,ephemeris="builtin").transform_to(frame)
    bright,dark=[],[]
    for i,r in enumerate(rows):
        if (r["field"],r["ccdid"],r["qid"],r["filtercode"],r["infobits"])!=("282","11","2","zr","0"):
            raise ValueError("metadata scope")
        if float(r["exptime"])!=30 or sun[i].alt.deg>=-18:
            continue
        ref=r["filefracday"]
        x=dict(ref=ref,night=ref[:8],jd=float(r["obsjd"]),air=float(r["airmass"]),
               seeing=float(r["seeing"]),moon=float(moon[i].alt.deg),sun=float(sun[i].alt.deg),
               separation=float(moon[i].separation(target[i]).deg),illumination=abs(float(r["moonillf"])))
        if not (1<=x["air"]<4 and 0<x["seeing"]<5):
            continue
        if x["moon"]>=10 and x["illumination"]>=.45 and 30<=x["separation"]<=120:
            bright.append(x)
        if x["moon"]<=-10:
            dark.append(x)
    limits=(.10,.35,26)
    selected,by_year=[],{}
    for year in ("2018","2019","2026"):
        a=[r for r in bright if r["night"].startswith(year)]
        b=[r for r in dark if r["night"].startswith(year)]
        candidates=[]
        for lit,early,late in product(a,b,b):
            if not early["night"]<lit["night"]<late["night"]:
                continue
            triplet=(early,lit,late)
            spans=tuple(max(r[k] for r in triplet)-min(r[k] for r in triplet)
                        for k in ("air","seeing","jd"))
            if any(d>cap for d,cap in zip(spans,limits,strict=True)):
                continue
            score=sum(d/cap for d,cap in zip(spans,limits,strict=True))
            candidates.append((score,tuple(r["ref"] for r in triplet),triplet,spans))
        used=set()
        taken=0
        for score,refs,triplet,spans in sorted(candidates):
            nights={r["night"] for r in triplet}
            if nights & used:
                continue
            early,lit,late=triplet
            selected.append(dict(year=year,darkEarlier=early,bright=lit,darkLater=late,
                                 spans=spans,score=score))
            used.update(nights)
            taken+=1
        by_year[year]=dict(brightNights=len({r["night"] for r in a}),darkNights=len({r["night"] for r in b}),
                          candidates=len(candidates),selected=taken)
    result=dict(schema="BKL046_M20_BRACKETED_TRIPLET_PLAN_V1",pins=PINS,metadataRows=metadata_rows,
                publicRowsAfterExclusions=len(rows),excludedNights=sorted(excluded),limits=limits,
                maximumMagzpRange=.25,byYear=by_year,membership=selected,
                aim="Compare lunar DN to dark background interpolated in time at the lunar visit, on common support. Use recorded dates and no fitted trends; keep all rejection outcomes.")
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))