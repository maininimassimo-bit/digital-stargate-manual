"""Freeze and screen independent ZTF M20 exposure candidates using archive logs."""
from collections import defaultdict
import csv
from datetime import datetime
from hashlib import sha256
import itertools
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
ROSTER="9cced7aaba93aa1500bfa69ccc68d13355d7f78793eacb89f7c7810d881ffcb2"
PRIOR_DAYS=("20180619","20180622","20180708","20180709")
MEDIAN=re.compile(r"global image median of good pixels\s*=\s*([-+]?[0-9.]+(?:[Ee][-+]?\d+)?)",re.I)


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return sha256(value).hexdigest()


def store(file,value):
    with (HERE/file).open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(value,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


def plan():
    path=HERE/"roster.csv"
    raw=path.read_bytes()
    need(digest(raw)==ROSTER,"Metadata roster changed")
    by_day=defaultdict(list)
    rows=list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    need(len(rows)==377 and len({r["filefracday"] for r in rows})==377,"Unexpected metadata roster")
    for row in rows:
        ref=row["filefracday"]
        need(row["field"]=="282" and row["ccdid"]=="8" and row["qid"]=="1"
             and row["filtercode"]=="zr" and re.fullmatch(r"2018\d{10}",ref),"Unexpected exposure")
        airmass=float(row["airmass"])
        seeing=float(row["seeing"])
        eligible=(ref[:8] not in PRIOR_DAYS and row["infobits"]=="0" and row["imgtypecode"]=="o"
                  and float(row["exptime"])==30 and 1.8<=airmass<=2.15 and 1.65<=seeing<=3.3
                  and row["ipac_pub_date"] and row["ipac_pub_date"][:10]<"2026-12-07")
        if eligible:
            score=abs(airmass-1.96)/.18+abs(seeing-2.78)/.6
            log=f"ztf_{ref}_000282_zr_c08_o_q1_sciimlog.txt"
            url=f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/2018/{ref[4:8]}/{ref[8:]}/{log}"
            by_day[ref[:8]].append(dict(ref=ref,airmass=airmass,seeingArcsec=seeing,score=score,log=log,url=url))
    candidates=[row for day,rows in sorted(by_day.items())
                for row in sorted(rows,key=lambda item:(item["score"],item["ref"]))[:3]]
    store("protocollo.json",dict(schema="BKL046_ZTF_M20_INDEPENDENT_EXPOSURE_SELECTION_V1",
                                 rosterSha256=ROSTER,rosterRows=377,excludedPreviousDays=PRIOR_DAYS,
                                 maximumLogsPerNight=3,candidates=candidates,
                                 minimumMedianDifferenceDn=150,maximumAirmassDifference=.12,
                                 maximumSeeingDifferenceArcsec=.45,maximumDaysApart=85,
                                 ranking=["maximumMedianDifference","minimumAirmassDifference","identifiers"],
                                 onlyCalibratedLogUsedForScreening=True))


def screen():
    protocol=(HERE/"protocollo.json").read_bytes()
    frozen=json.loads(protocol)
    seen,measurements=[],[]
    for row in frozen["candidates"]:
        path=HERE/"logs"/row["log"]
        if not path.exists():
            seen.append(dict(ref=row["ref"],status="NOT_DOWNLOADED"))
            continue
        data=path.read_bytes()
        text=data.decode("ascii")
        pattern=f"ztf_{row['ref']}_000282_zr_c08_o_q1"
        detected=MEDIAN.findall(text)
        need(pattern in text and len(detected)==1,"Log not linked to the exact exposure or inconsistent median")
        item=dict(row,status="OBSERVED",logSha256=digest(data),medianGoodPixelDn=float(detected[0]))
        seen.append(item)
        measurements.append(item)
    need(len(measurements)==len(seen),"Incomplete log roster")
    pairs=[]
    for a,b in itertools.combinations(measurements,2):
        bright,quiet=sorted((a,b),key=lambda row:row["medianGoodPixelDn"],reverse=True)
        days=abs((datetime.strptime(bright["ref"][:8],"%Y%m%d")-
                  datetime.strptime(quiet["ref"][:8],"%Y%m%d")).days)
        airmass=abs(a["airmass"]-b["airmass"])
        seeing=abs(a["seeingArcsec"]-b["seeingArcsec"])
        contrast=bright["medianGoodPixelDn"]-quiet["medianGoodPixelDn"]
        if 0<days<=frozen["maximumDaysApart"] and airmass<=frozen["maximumAirmassDifference"]                 and seeing<=frozen["maximumSeeingDifferenceArcsec"] and contrast>=frozen["minimumMedianDifferenceDn"]:
            pairs.append(dict(bright=bright["ref"],quiet=quiet["ref"],contrastDn=contrast,
                              airmassDifference=airmass,seeingDifferenceArcsec=seeing,daysApart=days))
    pairs.sort(key=lambda pair:(-pair["contrastDn"],pair["airmassDifference"],pair["bright"],pair["quiet"]))
    store(sys.argv[2],dict(schema="BKL046_ZTF_M20_INDEPENDENT_EXPOSURE_SCREEN_V1",
                          protocolSha256=digest(protocol),observations=seen,eligiblePairs=pairs,
                          selected=pairs[0] if pairs else None,rawNoiseCompared=False,
                          scientificClosures=0,nativeExecutions=0))


if __name__=="__main__":
    if sys.argv[1:] == ["plan"]:
        plan()
    else:
        need(len(sys.argv)==3 and sys.argv[1]=="screen","Unexpected invocation")
        screen()
