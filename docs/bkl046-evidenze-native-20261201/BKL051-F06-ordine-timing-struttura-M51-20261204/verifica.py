"""Reconcile chronology and the repeated row-profile signal in the M51 archives."""
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).parent
WORK=HERE.parent
PINS={
    "darkProfiles":"aa9fbe125f2bbbcd27fa39320668ff99f136ea25aa725547f486157d8fefd1b0",
    "darkReference":"7797116fa5195d6543194c58433363f62028dbb15d299f15f6b3c5bc52d63ab5",
    "biasProfiles":"758780ff6b855949307e7ca856e1a351560335b0511afd1366fef0520ca6298d",
    "inventory":"a7ca7902e32949466beb7ae465304ee9d38d2ade29247858491dd92dc3eb0f7e",
    "septemberFlats":"e15b4d1172ab3b539df3cfbbf0ea9acfefe8b61fa1f0f3d49f2986e009b56fa8",
    "material":"c4a89d5fa979de38ac264d8cf619c44204cc35fdfc6fe7bd353d73a1bc1e8120",
    "contract":"4c01249f7ab22f0ae310bd247e2e614675734437fdf3021bcb0f6db4cba02a3b",
}
DARK_SETTINGS={"INSTRUME":"695A-M","IMAGETYP":"DARK","GAIN":"15","OFFSET":"132","XBINNING":"1",
               "YBINNING":"1","SET-TEMP":"-10.0"}

def read(path,key):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Different pinned source: {key}")
    return raw

def timestamp(value):
    return datetime.fromisoformat(value)

def main():
    report=Path(sys.argv[1])
    dark=json.loads(read(WORK/"BKL051-F06-dark-struttura-righe-M51-20261204"/"riscontro.json","darkProfiles"))
    ref=json.loads(read(WORK/"BKL051-F06-dark-abbinati-settembre-M51-20261204"/"riscontro.json","darkReference"))
    bias=json.loads(read(WORK/"BKL051-F06-bias-anomalo-M51-20261204"/"riscontro.json","biasProfiles"))
    inventory=[json.loads(line) for line in read(WORK/"dark695-fd-search-20261023-r1"/"dark-header-rows.jsonl","inventory").splitlines()
               if line.strip()]
    matching=[row for row in inventory if all(row["keywords"].get(k)==[v] for k,v in DARK_SETTINGS.items())]
    flat=json.loads(read(WORK/"BKL051-F06-ripetizione-stagionale-M51-20261204"/"riscontro.json","septemberFlats"))
    material=json.loads(read("O:/BKL051-M51-F06-materiale-20261204/material.json","material"))
    contract=json.loads(read(material["calibrationContract"]["path"],"contract"))
    frames={row["inputRef"]:row for row in contract["snapshot"]["rows"]}
    reference={row["filter"]:row for row in ref["byFilter"]}
    dated=[]
    groups=[]
    for group in dark["groups"]:
        setup=reference[group["filter"]]
        exposure=Decimal(setup["exposureSeconds"])
        subset=sorted((r for r in matching if Decimal(r["keywords"]["EXPTIME"][0])==exposure),
                      key=lambda r:r["keywords"]["DATE-OBS"][0])
        if len(subset)!=5:
            raise ValueError("Frozen time group changed")
        rows=[]
        for i,(r,proof,measured) in enumerate(zip(subset,setup["sourceFrames"],group["byFrame"],strict=True),1):
            ident=f"D{i}"
            if proof["ref"]!=ident or measured["frame"]!=ident or proof["headerSha256"]!=r["headerSha256"]:
                raise ValueError("Frame chronology is not bound to the measured profile")
            fields=r["keywords"]
            time=timestamp(fields["DATE-OBS"][0])
            event=dict(source=f"{group['filter']}:{ident}",kind="DARK",dateObs=fields["DATE-OBS"][0],
                       exposureSeconds=str(exposure),filterAssociation=group["filter"])
            dated.append((time,event))
            rows.append(dict(**event,matchedAmplitude=measured["matchedBiasProfileAmplitude"],
                             ccdTemperature=fields.get("CCD-TEMP",[])))
        rest=[row["matchedAmplitude"] for row in rows[1:]]
        groups.append(dict(filter=group["filter"],rows=rows,firstMinusLaterMedian=rows[0]["matchedAmplitude"]-median(rest),
                           firstHasHighestAmplitude=rows[0]["matchedAmplitude"]>max(rest)))
    for group in flat["byFilter"]:
        for pair in group["septemberPairs"]:
            for key in pair["pair"]:
                r=frames[key]
                dated.append((timestamp(r["dateObs"]),dict(source=key,kind="FLAT",dateObs=r["dateObs"],
                                                         exposureSeconds=str(r["exposureSeconds"]),
                                                         filterAssociation=group["filter"])))
    observed=[(t,entry) for t,entry in sorted(dated,key=lambda row:row[0])]
    if len(observed)!=36 or len({t for t,_ in observed})!=36:
        raise ValueError("Frozen exposure chronology differs")
    before={}
    after={}
    for i,(t,row) in enumerate(observed):
        if i:
            prev_time,previous=observed[i-1]
            before[row["source"]]=dict(source=previous["source"],kind=previous["kind"],
                 gapAfterPreviousExposureSeconds=(t-prev_time).total_seconds()-float(previous["exposureSeconds"]))
        if i<len(observed)-1:
            next_time,following=observed[i+1]
            after[row["source"]]=dict(source=following["source"],kind=following["kind"],
                 gapBeforeFollowingExposureSeconds=(next_time-t).total_seconds()-float(row["exposureSeconds"]))
    for group in groups:
        for row in group["rows"]:
            row["previousInSelectedArchive"]=before.get(row["source"])
            row["followingInSelectedArchive"]=after.get(row["source"])
    bias_order=sorted(bias["frameMetadata"],key=lambda key:timestamp(bias["frameMetadata"][key]["dateObs"]))
    earliest=observed[0][1]
    result=dict(schema="BKL051_F06_M51_FIRST_FRAME_ARCHIVE_ORDER_V1",pins=PINS,
                darkGroups=groups,firstHighest=sum(row["firstHasHighestAmplitude"] for row in groups),
                firstBiasInCuratedOctoberSeries=bias_order[0],biasOrder=bias_order,
                earliestSelectedSeptemberExposure=earliest,selectedSeptemberExposureCount=len(observed),
                recordsContinuousCameraHistory=False,clockSynchronizationAttested=False,
                instrumentCauseEstablished=False,productionRuleQualified=False,
                nativeExecutions=0,scientificClosures=0)
    payload=json.dumps(result,sort_keys=True,allow_nan=False,indent=2)+"\n"
    with report.open("x", encoding="utf-8", newline="\n") as out:
        out.write(payload)

if __name__=="__main__":
    main()
