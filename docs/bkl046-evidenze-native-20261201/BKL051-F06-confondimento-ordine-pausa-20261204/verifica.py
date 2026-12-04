"""Check historical support and freeze an identifiable F06 acquisition design."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

PIN="4519671dfac493dbe51fdf181d703dc36c7b16179bff4d479c8f1bd7894362c7"
# Each rotation assigns a different arm to each ordinal position.
LATIN=((0,1,3,2),(1,2,0,3),(2,3,1,0),(3,0,2,1))


def number(row):
    return float(row["previousInSelectedArchive"]["gapAfterPreviousExposureSeconds"])


def contents(path):
    report=path.read_bytes()
    if sha256(report).hexdigest()!=PIN:
        raise ValueError("Historical report changed")
    return json.loads(report)


def audit(observed):
    dark=[(index==0,row) for group in observed["darkGroups"] for index,row in enumerate(group["rows"])]
    first=[r for flag,r in dark if flag]
    later=[r for flag,r in dark if not flag]
    if len(first)!=4 or len(later)!=16:
        raise ValueError("Historical sample changed")
    first_gap=sorted(map(number,first))
    later_gap=sorted(map(number,later))
    interval=(later_gap[-1],first_gap[0])
    cut=sum(interval)/2
    exact=all((number(row)>cut)==flag for flag,row in dark)
    return dict(firstFrames=len(first),subsequentFrames=len(later),firstGapRangeSeconds=[first_gap[0],first_gap[-1]],
                subsequentGapRangeSeconds=[later_gap[0],later_gap[-1]],
                sharedGapSupportSeconds=max(0.0,min(first_gap[-1],later_gap[-1])-max(first_gap[0],later_gap[0])),
                empiricalSeparatingGapIntervalSeconds=interval,firstLabelExactlyEqualsBinarizedGap=exact,
                observedDarkToDarkFirstFrames=sum(r["previousInSelectedArchive"]["kind"]=="DARK" for r in first),
                observedFlatToDarkFirstFrames=sum(r["previousInSelectedArchive"]["kind"]=="FLAT" for r in first),
                controlledCauseIdentified=False)


def design():
    arms=tuple(product(("short","long"),("stay","switch")))
    blocks=[]
    for session in (1,2):
        orders=LATIN if session==1 else tuple(tuple(reversed(row)) for row in reversed(LATIN))
        for repetition, order in enumerate(orders,1):
            for position, arm in enumerate(order,1):
                idle, change=arms[arm]
                old_duration="D1" if (repetition+session)%2==0 else "D2"
                target=old_duration if change=="stay" else ("D1" if old_duration=="D2" else "D2")
                blocks.append(dict(session=session,block=repetition,position=position,gap=idle,
                                   priorDuration=old_duration,targetDuration=target,durationChange=change,
                                   framesAtTarget=5,retainEveryFrame=True))
    for session in (1,2):
        rows=[row for row in blocks if row["session"]==session]
        for gap,change in arms:
            seen=[row for row in rows if (row["gap"],row["durationChange"])==(gap,change)]
            assert {row["position"] for row in seen}=={1,2,3,4}
            assert sorted(row["targetDuration"] for row in seen)==["D1","D1","D2","D2"]
            assert all((row["targetDuration"]!=row["priorDuration"])==(change=="switch") for row in seen)
    connection=[]
    for session in (1,2):
        order=("reconnect","remain_connected") if session==1 else ("remain_connected","reconnect")
        for duration in ("D1","D2"):
            for arm in order:
                connection.append(dict(session=session,duration=duration,arm=arm,
                                       matchedElapsedTimeFromLastExposure=True,framesAtTarget=5))
    return dict(connectedBlocks=blocks,connectionControls=connection,operational=False,
                shortVsLong="Set physical idle intervals before collection; log actual elapsed time and connection state",
                D1VsD2="Select two supported durations on the actual camera; keep target duration fixed within a block",
                required=["camera serial and driver versions","timestamped connect/ready and exposure transitions",
                          "constant gain/offset/binning/temperature","recorded illumination monitor for flats",
                          "preserve all original frames without new exclusion"],
                estimator="First centered-row profile projection minus median of next four; compare matched blocks and repeat across sessions")


def main():
    source,out=map(Path,sys.argv[1:])
    result=dict(schema="BKL051_F06_FIRST_FRAME_OVERLAP_AND_DESIGN_V1",historicalReportSha256=PIN,
                archivalAudit=audit(contents(source)),prospectiveDesign=design(),
                nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as report:
        json.dump(result,report,sort_keys=True,indent=2,allow_nan=False)
        report.write("\n")
    print(json.dumps(result["archivalAudit"],sort_keys=True))


if __name__=="__main__":
    main()