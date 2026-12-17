"""Reconcile the archived M51 campaign headers against the independent catalogue."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re
import sys


HERE=Path(__file__).resolve().parent
WORK=HERE.parent
CAMPAIGN=r"D:\M51_C8"
WINDOW={"2026-03-21","2026-03-22","2026-03-23"}
DATE_HINT=re.compile(r"(?<!\d)(?:2026[-_. ]?03[-_. ]?2[123]|2[123][-_. ]?03[-_. ]?2026)(?!\d)")
FORMATS={".fits",".fit",".fts",".xisf"}
SOURCES={
    "catalogue":("archive-suitability-20261023-r1/inventory-files.jsonl",
                 "ee84122a2fc0828dff26a9f16154f04b3b83af99963dc5fc76ac00a26fcceac5"),
    "campaignHeaders":("M51-campaign-provenance-20261023-r1/all-image-headers.jsonl",
                        "1246b2bb0baeda648205c2e60c0ddb9dc60750a5c9c489dc6914ffeef0970cf7"),
    "campaignScan":("M51-campaign-provenance-20261023-r1/scan-result.json",
                     "0b1d02773b26f696907a32a42969fd9d10edab7fcd77bc20c6c289414579a060"),
    "originalDarkHeaders":("M51-original-darks-E-20261023-r1/original-dark-records.jsonl",
                            "2975db2bc3b883e6b91331607c483de160c3a7f410dcd5a6d95e4cf666df1dec"),
}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def data(key):
    rel,pin=SOURCES[key]
    raw=(WORK/rel).read_bytes()
    need(sha256(raw).hexdigest()==pin,f"Archive pin mismatch: {key}")
    return raw


def jsonlines(raw):
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def identifier(row):
    return str(PureWindowsPath(row["path"])).casefold()


def days(row):
    return {entry[:10] for entry in row["keywords"].get("DATE-OBS",[])}


def main():
    report=Path(sys.argv[1])
    scan=json.loads(data("campaignScan"))
    catalog=jsonlines(data("catalogue"))
    headers=jsonlines(data("campaignHeaders"))
    raw_dark=[row["original"] for row in jsonlines(data("originalDarkHeaders"))]
    in_campaign=[r for r in catalog if r["root"].casefold()==CAMPAIGN.casefold()]
    candidates={identifier(r):r for r in in_campaign if r["extension"].casefold() in FORMATS}
    mapped={identifier(r):r for r in headers}
    need(scan["errors"]==[] and scan["headersRead"]==scan["inventoryImages"]==
         len(headers)==len(mapped)==len(candidates)==461 and mapped.keys()==candidates.keys(),
         "Campaign catalogue coverage mismatch")
    for path,row in mapped.items():
        need(all(row[k]==candidates[path][k] for k in ("bytes","mtimeNS","fileID","extension")) and
             not row["pixelDataRead"],"Campaign header identity mismatch")
    types=Counter("/".join(r["keywords"].get("IMAGETYP",[])) or "UNKNOWN" for r in headers)
    dated=Counter("/".join(r["keywords"].get("IMAGETYP",[])) or "UNKNOWN" for r in headers if days(r)&WINDOW)
    flagged=[]
    for row in headers:
        kind=row["keywords"].get("IMAGETYP",[])
        if any("DARK" in label.upper() for label in kind):
            flagged.append(dict(type=kind,dates=sorted(days(row)),headerSha256=row["headerSha256"],
                               durationSeconds=row["keywords"].get("EXPTIME",[])))
    previous=[r for r in catalog if r["extension"].casefold() in FORMATS and DATE_HINT.search(r["relative"])]
    overlap=[r for r in previous if identifier(r) in mapped]
    historical=[]
    for r in raw_dark:
        need(r["fullFileHashComputed"] and len(r["fullFileSha256"])==64 and
             r["headerBoundToHashedStream"],"Dark evidence was not bound")
        historical.extend(days(r))
    need(len(raw_dark)==len({r["fullFileSha256"] for r in raw_dark})==150 and historical,"Raw dark coverage")
    result=dict(schema="BKL051_F06_M51_MARCH_CAMPAIGN_DARK_PROVENANCE_V1",
                pins={key:pin for key,(_,pin) in SOURCES.items()},historicCampaignHeaders=len(mapped),
                historicCampaignTypes=dict(types),historicCampaignTypesWithinWindow=dict(dated),
                darkProducts=sorted(flagged,key=lambda row:row["durationSeconds"]),
                rawDarkOriginals=len(raw_dark),rawDarkDateRange=[min(historical),max(historical)],
                rawDarkOriginalsInWindow=sum(bool(days(r)&WINDOW) for r in raw_dark),
                datedPathSelection=len(previous),datedPathSelectionCoveredByCampaignHeaders=len(overlap),
                datedPathSelectionOutsideCampaign=len(previous)-len(overlap),
                darkFlatFoundInHistoricCampaign=any(row["type"]==["DARK"] and set(row["dates"])&WINDOW for row in flagged),
                archiveExhaustiveOutsideCampaign=False,originalFilesOpened=False,pixelDataRead=False,
                nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("pins","darkProducts")}))


if __name__=="__main__":
    main()