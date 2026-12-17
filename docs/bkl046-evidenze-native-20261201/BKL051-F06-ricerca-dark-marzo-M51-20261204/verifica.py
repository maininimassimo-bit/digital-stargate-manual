"""Look for near-date dark controls in the frozen M51 archive inventory."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


HERE=Path(__file__).resolve().parent
WORK=HERE.parent
INVENTORY=WORK/"archive-suitability-20261023-r1"
INDEX=INVENTORY/"inventory-files.jsonl"
SAMPLED=INVENTORY/"sample-header-rows-complete.jsonl"
ORIGINALS=WORK/"M51-original-darks-E-20261023-r1"/"original-dark-records.jsonl"
DARK_HEADERS=WORK/"dark695-fd-search-20261023-r1"/"dark-header-rows.jsonl"
PINS={
    "inventory":"ee84122a2fc0828dff26a9f16154f04b3b83af99963dc5fc76ac00a26fcceac5",
    "reader":"7c56fc19fe8838ebeab284171cbb9d95c2e95fb78a9bfe3b106f55e79c040869",
    "sampled":"a2752c3abf61bec988e5b02899cdd5fa4f5aa49133b16086a40e5657f3fbb9f6",
    "originalDarkHeaders":"2975db2bc3b883e6b91331607c483de160c3a7f410dcd5a6d95e4cf666df1dec",
    "namedDarkHeaders":"a7ca7902e32949466beb7ae465304ee9d38d2ade29247858491dd92dc3eb0f7e",
}
EXPOSURES=set(map(Decimal,("2","2.52041","2.80102","15","27.33291")))
DAYS={"2026-03-21","2026-03-22","2026-03-23"}
DATE_HINT=re.compile(r"(?<!\d)(?:2026[-_. ]?03[-_. ]?2[123]|2[123][-_. ]?03[-_. ]?2026)(?!\d)")
SETTINGS={"INSTRUME":"695A-M","XBINNING":"1","YBINNING":"1","GAIN":"15","OFFSET":"132","SET-TEMP":"-10.0"}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def pinned(path,name):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==PINS[name],f"Input pin changed: {name}")
    return raw


def jsonlines(raw):
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def key(row):
    return sha256((row["root"]+"|"+row["relative"]).encode()).hexdigest()


def day(header):
    return tuple(value[:10] for value in header.get("DATE-OBS",[]))


def is_dark(header):
    return tuple(type_.strip().upper() for type_ in header.get("IMAGETYP",[]))==("DARK",)


def is_matching_hardware(header):
    return all(header.get(k)==[v] for k,v in SETTINGS.items())


def compatible(header):
    return is_dark(header) and is_matching_hardware(header)


def inspect(rec,reader):
    source=Path(rec["path"])
    root=Path(rec["root"])
    try:
        if root.drive not in {"F:","D:"} or not source.is_relative_to(root):
            raise ValueError("PATH_SCOPE")
        if source.resolve(strict=True)!=root.resolve(strict=True)/source.relative_to(root):
            raise ValueError("RESOLVED_SCOPE")
        row=reader(rec)
        return key(rec),row,None
    except (OSError,ValueError,UnicodeError) as error:
        return key(rec),None,dict(kind=type(error).__name__,status=getattr(error,"winerror",None),
                                 reason=str(error) if isinstance(error,ValueError) else None)


def main():
    report=Path(sys.argv[1])
    raw=pinned(INVENTORY/"header_reader.py","reader")
    scope={"__name__":"archived_header_reader","__file__":str(INVENTORY/"header_reader.py")}
    exec(compile(raw,scope["__file__"],"exec"),scope)
    inventory=jsonlines(pinned(INDEX,"inventory"))
    originals=[r["original"] for r in jsonlines(pinned(ORIGINALS,"originalDarkHeaders"))]
    dark_headers=jsonlines(pinned(DARK_HEADERS,"namedDarkHeaders"))
    sampled=jsonlines(pinned(SAMPLED,"sampled"))
    selected=[r for r in inventory if r["extension"].casefold() in {".fits",".fit",".fts",".xisf"}
              and DATE_HINT.search(r["relative"])]
    need(selected and len(originals)==150 and len(dark_headers)==1775,"Archive scope changed")
    with ThreadPoolExecutor(max_workers=8) as pool:
        observed=list(pool.map(lambda row:inspect(row,scope["header"]),selected))
    failures={fingerprint:issue for fingerprint,_,issue in observed if issue is not None}
    retained=[(fingerprint,row) for fingerprint,row,issue in observed if issue is None]
    actual=[(fingerprint,row) for fingerprint,row in retained if set(day(row["keywords"]))&DAYS]
    matching_darks=[]
    flat_controls=Counter()
    for fingerprint,row in actual:
        h=row["keywords"]
        if not is_matching_hardware(h):
            continue
        if compatible(h):
            values=h.get("EXPTIME",[])
            matching_darks.append(dict(ref=fingerprint,headerSha256=row["headerSha256"],days=day(h),
                       durationSeconds=values,exactExposure=len(values)==1 and Decimal(values[0]) in EXPOSURES))
        if h.get("IMAGETYP")==["FLAT"] and len(h.get("EXPTIME",[]))==1 and Decimal(h["EXPTIME"][0]) in EXPOSURES:
            flat_controls[(h["EXPTIME"][0],day(h)[0])]+=1
    sample_march=[r["keywords"] for r in sampled if set(day(r["keywords"]))&DAYS]
    sample_darks=[h for h in sample_march if compatible(h)]
    source_counts=dict(Counter(r["root"][:2] for r in selected))
    result=dict(schema="BKL051_F06_M51_MARCH_DARK_CATALOGUE_SCREEN_V1",
                pins=PINS,archiveIndexRows=len(inventory),selectedByDatedPath=len(selected),
                successfullyRead=len(retained),headersActuallyInDateWindow=len(actual),selectedSourceDriveCounts=source_counts,
                readFailuresByWin32=dict(Counter(str(row["status"]) for row in failures.values())),
                archivedSampleHeaderCount=len(sampled),archivedSampleHeadersWithinWindow=len(sample_march),
                archivedSampleDarkMatchesWithinWindow=len(sample_darks),
                imageTypesInActualWindow=dict(Counter("/".join(r["keywords"].get("IMAGETYP",[])) or "UNKNOWN" for _,r in actual)),
                ownerLocatedOriginalDarkHeaders=len(originals),
                priorDarkNamedHeaders=len(dark_headers),
                originalDarkHeadersWithinWindow=sum(bool(set(day(r["keywords"]))&DAYS) for r in originals),
                darkNamedMatchingHardwareWithinWindow=sum(compatible(r["keywords"]) and bool(set(day(r["keywords"]))&DAYS) for r in dark_headers),
                matchingMarchFlats=[dict(durationSeconds=t,date=d,count=n) for (t,d),n in sorted(flat_controls.items())],
                coveredDarkDurationsSeconds=sorted(str(x) for x in EXPOSURES),candidateDarks=matching_darks,
                sameSessionDarkQualified=False,pixelDataRead=False,nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({k:result[k] for k in ("archiveIndexRows","selectedByDatedPath","successfullyRead",
             "headersActuallyInDateWindow","imageTypesInActualWindow","matchingMarchFlats","candidateDarks")}))
    print(json.dumps(dict(failureCount=len(failures),failureKinds=dict(Counter((e["reason"] or e["kind"]) for e in failures.values())))))


if __name__=="__main__":
    main()