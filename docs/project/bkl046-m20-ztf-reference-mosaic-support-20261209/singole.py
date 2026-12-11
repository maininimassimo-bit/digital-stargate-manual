from collections import defaultdict
from csv import DictReader
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

PIN="69a55b4728906c4d7ab3ab4fdc9c5b4086f31e892372c9ba6977a45f262d1bf3"
CHECKER="cdbba554dc8bba429a5314aa43c82d855dc976b5669908e82c64cc1dd8792d1a"


def greedy(rows, count):
    uncovered=np.ones(count,dtype=bool)
    chosen=[]
    remaining=list(rows)
    while uncovered.any() and remaining:
        index=max(range(len(remaining)),key=lambda i:int(np.count_nonzero(uncovered&remaining[i][1])))
        meta,mask=remaining.pop(index)
        gain=int(np.count_nonzero(uncovered&mask))
        if not gain:
            break
        chosen.append(dict(meta,newGridPoints=gain))
        uncovered&=~mask
    return dict(covered=int(np.sum(~uncovered)),contributors=chosen)


def main(root,target,output):
    checker=root/"verifica.py"
    assert sha256(checker.read_bytes()).hexdigest()==CHECKER
    adapter=runpy.run_path(str(checker))
    raw=(root/"sci.csv").read_bytes()
    with target.open("rb") as stream:
        assert sha256(raw).hexdigest()==PIN and adapter["file_digest"](stream,"sha256").hexdigest()==adapter["TARGET"]
    header=fits.getheader(target)
    wcs=WCS(header,naxis=2)
    width,height=header["NAXIS1"],header["NAXIS2"]
    observed=adapter["Time"](header["OBSMJD"],format="mjd",scale="utc").to_datetime(timezone=adapter["timezone"].utc)
    entries=[]
    csv=list(DictReader(raw.decode("ascii").splitlines()))
    assert len(csv)==456
    for row in csv:
        assert row["filtercode"]=="zr" and int(row["infobits"])==0
        night=row["filefracday"][:8]
        assert night.startswith("2025") and len(row["filefracday"])==14 and row["filefracday"].isdigit()
        row=dict(row,rfid=f'{row["filefracday"]}/{row["field"]}/{row["ccdid"]}/{row["qid"]}',
                 startobsdate=row["obsdate"],endobsdate=row["obsdate"],nframes="1")
        meta,normals=adapter["define"](row,observed)
        assert meta["intervalExcludesTarget"]
        entries.append((dict(meta,night=night),normals))
    assert len({meta["rfid"] for meta,_ in entries})==len(entries)
    result={}
    for margin in (0,64):
        side=257
        x,y=np.meshgrid(np.linspace(-.5-margin,width-.5+margin,side),
                        np.linspace(-.5-margin,height-.5+margin,side))
        points=wcs.pixel_to_world(x.ravel(),y.ravel()).icrs.cartesian.xyz.value.T
        masks=defaultdict(list)
        for meta,normals in entries:
            mask=np.all(points@normals.T>=-1.e-13,axis=1)
            if mask.any():
                masks[meta["night"]].append((meta,mask))
        ranked=[dict(greedy(items,len(points)),night=night) for night,items in sorted(masks.items())]
        ranked.sort(key=lambda row:(-row["covered"],len(row["contributors"]),row["night"]))
        overall=greedy([item for night in sorted(masks) for item in masks[night]],len(points))
        result[str(margin)]=dict(samples=len(points),availableNights=len(ranked),
                                  coveringNights=sum(row["covered"]==len(points) for row in ranked),
                                  topRankedNights=ranked[:3],allNightUnion=overall)
    report=dict(schema="BKL046_M20_ZTF_SINGLE_EPOCH_REFERENCE_GEOMETRY_V1",targetSha256=adapter["TARGET"],
                irsaQuerySha256=PIN,rows=len(entries),coverage=result,physicalPixelValidityConfirmed=False,
                absoluteDiffuseBackgroundVerified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
