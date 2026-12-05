"""Find real temporal-order changes and same-pointing controls in the IGAPS index."""
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
from itertools import combinations, product
from math import acos, cos, degrees, radians, sin, sqrt
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,sys.argv.pop(1))
from astropy.io import fits
import numpy as np

INDEX="dd3dbb16d8950b2d9ef445870e05e5d2823c27e456b489a3c04aeb050a514342"
COHORT="3f055e58aadc710e6749b236d0adb90ab905b18d0c15f64aec4e09ef664bc308"
PATTERN=re.compile(r"([0-9]{4})(o?)_([a-z]{3})([0-9]{4})")
CCD_SET={1,2,3,4}
GAPS={"benchmark":[240,420],"extended":[120,900]}


def get(path,pin):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    return raw


def runs(table):
    take=(table["band"]=="r_i") & table["uni_cal"] & np.isin(table["qcgrade"],["A","A+","A++","B"])
    take&=(table["seeing"]<=2) & np.isfinite(table["exptime"]) & (table["exptime"]>0)
    take&=np.char.str_len(table["confmap"])>3
    matches={}
    for row in table[take]:
        field=PATTERN.fullmatch(row["fieldid"].strip())
        if not field:
            continue
        family,offset,_,epoch=field.groups()
        try:
            date=datetime.fromisoformat(row["utstart"].strip())
        except ValueError:
            continue
        run,ccd=int(row["run"]),int(row["ccd"])
        key=(family,bool(offset),int(epoch),run,date.date().isoformat())
        group=matches.setdefault(key,{})
        if ccd in group:
            raise ValueError("Unexpected repeated run and CCD")
        group[ccd]=(date,float(row["exptime"]),float(row["seeing"]),float(row["ra"]),float(row["dec"]))
    out=[]
    for (family,offset,epoch,run,night), group in matches.items():
        if set(group)!=CCD_SET:
            continue
        start,exposure,seeing,ra,dec=zip(*group.values())
        assert len(set(x.date() for x in start))==1
        if max(exposure)-min(exposure)>0.011:
            continue
        vectors=[(cos(radians(d))*cos(radians(r)),cos(radians(d))*sin(radians(r)),sin(radians(d)))
                 for r,d in zip(ra,dec,strict=True)]
        xyz=[sum(component) for component in zip(*vectors,strict=True)]
        norm=sqrt(sum(axis*axis for axis in xyz))
        out.append(dict(family=family,offset=offset,night=night,epoch=epoch,run=run,
                        earliest=min(start),latest=max(start),exposure=sum(exposure)/4,
                        maximumSeeing=max(seeing),center=[axis/norm for axis in xyz]))
    return out


def duration(a,b):
    low,high=sorted((a["exposure"],b["exposure"]))
    if high/low>1.05:
        return None
    if 8<=low<=high<=12:
        return "short"
    if 25<=low<=high<=35:
        return "long"
    return "other"


def describe(a,b):
    if a["latest"]<b["earliest"]:
        return "nominalFirst",(b["earliest"]-a["latest"]).total_seconds()
    if b["latest"]<a["earliest"]:
        return "offsetFirst",(a["earliest"]-b["latest"]).total_seconds()
    return "unresolved",None


def record(a,b,gap,kind,group,used):
    return dict(family=a["family"],night=a["night"],epoch=a["epoch"],runs=[a["run"],b["run"]],
                exposureSeconds=[a["exposure"],b["exposure"]],maximumSeeing=[a["maximumSeeing"],b["maximumSeeing"]],
                center=a["center"],nominalUtc=a["earliest"].isoformat(),gapSeconds=gap,type=kind,durationGroup=group,sharesCohortRun=bool({a["run"],b["run"]}&used))


def main(out,index,cohort):
    get(index,INDEX)
    used={run for field in json.loads(get(cohort,COHORT))["fields"] for run in field["runs"]}
    with fits.open(index,memmap=False) as hdus:
        exposures=runs(hdus[1].data)
    by_night=defaultdict(lambda:{False:[],True:[]})
    for row in exposures:
        by_night[(row["family"],row["night"])][row["offset"]].append(row)
    comparisons=defaultdict(Counter)
    controls=[]
    reversals=[]
    matched=[]
    nominal_by_family=defaultdict(list)
    nominal_by_night=defaultdict(list)
    for ordered in by_night.values():
        direct=[]
        inverse=[]
        for a,b in product(ordered[False],ordered[True]):
            length=duration(a,b)
            if length is None:
                continue
            order,gap=describe(a,b)
            comparisons[(a["epoch"],length)][order]+=1
            if gap is None or not 120<=gap<=900:
                continue
            item=record(a,b,gap,order,length,used)
            if order=="offsetFirst":
                reversals.append(item)
                inverse.append(item)
            else:
                direct.append(item)
                if not item["sharesCohortRun"]:
                    nominal_by_family[item["family"]].append(item)
                    nominal_by_night[item["night"]].append(item)
        for a,b in product(direct,inverse):
            if (not a["sharesCohortRun"] and not b["sharesCohortRun"]
                and a["durationGroup"]==b["durationGroup"] and set(a["runs"]).isdisjoint(b["runs"])
                and abs(a["gapSeconds"]-b["gapSeconds"])<=90
                and max(a["exposureSeconds"]+b["exposureSeconds"])/
                    min(a["exposureSeconds"]+b["exposureSeconds"])<=1.05):
                matched.append(dict(nominalFirst=a,offsetFirst=b))
        for sign,group in ordered.items():
            values=sorted(group,key=lambda row:(row["earliest"],row["run"]))
            for a,b in combinations(values,2):
                gap=(b["earliest"]-a["latest"]).total_seconds()
                length=duration(a,b)
                if length and 120<=gap<=900:
                    controls.append(record(a,b,gap,"offsetRepeat" if sign else "nominalRepeat",length,used))
    cross_night=[]
    for reverse in reversals:
        if reverse["sharesCohortRun"]:
            continue
        for direct in nominal_by_family[reverse["family"]]:
            days=abs((datetime.fromisoformat(reverse["night"])-datetime.fromisoformat(direct["night"])).days)
            gap=abs(reverse["gapSeconds"]-direct["gapSeconds"])
            exp=reverse["exposureSeconds"]+direct["exposureSeconds"]
            seeing=max(abs(a-b) for a,b in zip(reverse["maximumSeeing"],direct["maximumSeeing"],strict=True))
            if (1<=days<=90 and direct["epoch"]==reverse["epoch"] and gap<=90 and
                direct["durationGroup"]==reverse["durationGroup"] and
                max(exp)/min(exp)<=1.05 and seeing<=0.5 and
                set(direct["runs"]).isdisjoint(reverse["runs"])):
                cross_night.append(dict(nominalFirst=direct,offsetFirst=reverse,
                    nightSeparationDays=days,gapDifferenceSeconds=gap,maximumSeeingDifferenceArcsec=seeing))
    cross_night.sort(key=lambda row:(row["nightSeparationDays"],row["gapDifferenceSeconds"],
        row["maximumSeeingDifferenceArcsec"],row["nominalFirst"]["runs"],row["offsetFirst"]["runs"]))
    other_fields=defaultdict(list)
    for reverse in reversals:
        if reverse["sharesCohortRun"]:
            continue
        for direct in nominal_by_night[reverse["night"]]:
            if direct["family"]==reverse["family"]:
                continue
            seconds=abs((datetime.fromisoformat(reverse["nominalUtc"])-
                         datetime.fromisoformat(direct["nominalUtc"])).total_seconds())
            gap=abs(reverse["gapSeconds"]-direct["gapSeconds"])
            dot=sum(a*b for a,b in zip(reverse["center"],direct["center"],strict=True))
            separation=degrees(acos(max(-1.,min(1.,dot))))
            exp=reverse["exposureSeconds"]+direct["exposureSeconds"]
            seeing=max(abs(a-b) for a,b in zip(reverse["maximumSeeing"],direct["maximumSeeing"],strict=True))
            if (seconds<=3600 and 1.25<=separation<=4 and gap<=90 and
                direct["durationGroup"]==reverse["durationGroup"] and max(exp)/min(exp)<=1.05 and seeing<=0.5
                and set(direct["runs"]).isdisjoint(reverse["runs"])):
                other_fields[reverse["night"]].append(dict(nominalFirst=direct,offsetFirst=reverse,
                    seconds=seconds,gapDifferenceSeconds=gap,skySeparationDegrees=separation,
                    maximumSeeingDifferenceArcsec=seeing))
    selected=[min(choices,key=lambda row:(row["seconds"],row["skySeparationDegrees"],
        row["gapDifferenceSeconds"],row["nominalFirst"]["runs"],row["offsetFirst"]["runs"]))
        for night,choices in sorted(other_fields.items())]
    key=lambda item:(item["night"],item["family"],item["runs"])
    reversals.sort(key=key)
    controls.sort(key=key)
    matched.sort(key=lambda row:key(row["nominalFirst"])+tuple(row["offsetFirst"]["runs"]))
    report=dict(schema="BKL046_IGAPS_CCD2_EXTENDED_METADATA_V1",indexSha256=INDEX,cohortSha256=COHORT,
                completeRuns=len(exposures),byEpochAndDuration=[
                    dict(epoch=epoch,durationGroup=length,**counts) for (epoch,length),counts in sorted(comparisons.items())],
                reversedPairs=reversals,samePointingPairs=controls,matchedDisjointQuadruples=matched,
                matchedAcrossNights=cross_night,crossNightLimits=dict(days=90,gapSeconds=90,seeingArcsec=0.5),
                sameNightOtherFieldMatchCounts={k:len(v) for k,v in sorted(other_fields.items())},
                bestOtherFieldMatchesPerNight=selected,
                sameNightOtherFieldLimits=dict(seconds=3600,skySeparationDegrees=[1.25,4],gapSeconds=90,seeingArcsec=0.5),
                boundariesSeconds=GAPS,allCandidateCountsMayShareRuns=True,pixelArraysRead=0,
                scientificClosure=False)
    data=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with out.open("xb") as stream:
        stream.write(data)
    assert out.read_bytes()==data
    print(sha256(data).hexdigest())
    for name,group in (("reverse",reversals),("controls",controls)):
        print(name,len(group),len({item["night"] for item in group}),
              sum(240<=item["gapSeconds"]<=420 for item in group))
    print("matched",len(matched),len({item["nominalFirst"]["night"] for item in matched}))
    print("matched cross night",len(cross_night),len({r["nominalFirst"]["family"] for r in cross_night}))
    print("same night other fields",sum(map(len,other_fields.values())),len(selected))
    print([(row["nominalFirst"]["night"],row["nominalFirst"]["family"],row["offsetFirst"]["family"]) for row in selected])


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
