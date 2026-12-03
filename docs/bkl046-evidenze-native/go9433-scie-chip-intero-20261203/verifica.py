from collections import Counter
import hashlib
import json
from pathlib import Path
import sys


SOURCE="823b4d65f2495b30b55ada5a48bc2f5e86de023abc869ac6be0f6a5d9e5e5783"
TRAILS="da3d076189f23de6feb45cafbfcfbfb1cb053ccc7a32b84d710a86b5dea12a80"


def pinned(path,wanted):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Different source: {path.name}")
    return raw


def trace(flags,x,y):
    height,width=flags.shape
    seeds={(y+dy,x+dx) for dy in range(-3,4) for dx in range(-3,4)
           if dx*dx+dy*dy<=9 and flags[y+dy,x+dx]&256}
    if not seeds:
        raise ValueError("No frozen core seed")
    found=set(seeds)
    queue=list(seeds)
    while queue:
        row,col=queue.pop()
        for rr,cc in ((row-1,col),(row+1,col),(row,col-1),(row,col+1)):
            if (0<=rr<height and 0<=cc<width and (rr,cc) not in found and flags[rr,cc]&256):
                found.add((rr,cc))
                queue.append((rr,cc))
    positions=sorted(found)
    distances=[(yy-y,xx-x) for yy,xx in positions]
    ymin,ymax=min(dy for dy,_ in distances),max(dy for dy,_ in distances)
    xmin,xmax=min(dx for _,dx in distances),max(dx for _,dx in distances)
    edges=dict(y0=sum(yy==0 for yy,_ in positions),yLast=sum(yy==height-1 for yy,_ in positions),
               x0=sum(xx==0 for _,xx in positions),xLast=sum(xx==width-1 for _,xx in positions))
    flags_summary=Counter(int(flags[yy,xx]) for yy,xx in positions)
    return dict(seedPixels=len(seeds),connectedPixels=len(found),relativeX=[xmin,xmax],relativeY=[ymin,ymax],
                beyond145PixelStamp=sum(max(abs(dy),abs(dx))>=72 for dy,dx in distances),
                detectorBoundaryPixels=edges,reachesDetectorBoundary=any(edges.values()),
                flagsCounts=dict(sorted(flags_summary.items())),columnCount=len({x for _,x in positions}))


def main():
    directory,archive,dependencies=map(Path,sys.argv[1:])
    frozen=archive/"BKL046-GO9433-scie-finestra-estesa-20261203"/"riscontro.json"
    cases=json.loads(pinned(frozen,TRAILS))["rows"]
    labels=("visit01","visit95")
    target={label:{r["ordinal"] for r in cases if r["windowCensored"]
                   and r["visits"][label]["72"]["status"]=="TRAIL_TOUCHES_WINDOW"} for label in labels}
    if [len(target[label]) for label in labels]!=[2,2]:
        raise ValueError("Frozen cohort differs")
    source=archive/"bkl046-ngc104-go9433-aperture-v762"/"flux-aperture.py"
    prefix,separator,_=pinned(source,SOURCE).decode().partition("one,reg1=visit(")
    trigger="            status[i]=compare(p1,p2,a,adq,b,bdq,pams[chip],ae,be)"
    if not separator or prefix.count(trigger)!=1:
        raise ValueError("Frozen traversal changed")
    prefix=prefix.replace(trigger,"            status[i]=trace_case(i,p2,bdq,chip)")
    ns={"__name__":"pinned_aperture","__file__":str(source)}
    args=sys.argv
    try:
        sys.argv=[str(source),str(archive/"bkl046-ngc104-go9433-fits-v756"),
                  str(archive/"bkl046-ngc104-go9433-short-matches-v757"/"short-matches.json"),
                  str(directory/"unused-original-output.json"),str(dependencies),
                  str(archive/"bkl046-ngc104-go9433-pam-v759")]
        exec(compile(prefix,str(source),"exec"),ns)
    finally:
        sys.argv=args

    np=ns["np"]
    observed=[]
    for label,parms in zip(labels,(("j6mf01b0q","j6mf01b1q","first","sourceExtension"),
                                   ("j6mf95l3q","j6mf95l4q","second","targetExtension")),strict=True):
        def trace_case(i,position,dq,chip):
            if i not in target[label]:
                return None
            x,y=map(int,np.rint(position))
            result=trace(dq,x,y)
            if result["beyond145PixelStamp"]<=0:
                raise ValueError("Full detector trace contradicts the preceding window result")
            return dict(visit=label,ordinal=i,chip=chip,center=[x,y],**result)

        ns["trace_case"]=trace_case
        rows,_=ns["visit"](*parms)
        observed.extend(rows[i] for i in sorted(target[label]))
    report=dict(schema="BKL046_GO9433_EXTENDED_TRAIL_FULL_CHIP_DIAGNOSTIC_V1",
                sourceSha256=SOURCE,precedingReportSha256=TRAILS,observations=observed,
                absoluteFluxVerified=False,nativeExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
