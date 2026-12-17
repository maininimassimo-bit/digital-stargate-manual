"""Check whether geometric footprint matches contain variable pixel data."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

from astropy.io import fits
import numpy as np


INVENTORY="929ab818dd6fa0eeab43831cc5c7dcdcf3327250f9412d02ea156547da9efe45"


def main(root,output):
    raw=(root/"acquisizione.json").read_bytes()
    assert sha256(raw).hexdigest()==INVENTORY
    rows=[]
    for target in json.loads(raw)["report"]:
        for tile,products in sorted(target["demcelsTiles"].items()):
            for p in products:
                raw=(root/"fits"/target["target"]/p["file"]).read_bytes()
                assert len(raw)==p["bytes"] and sha256(raw).hexdigest()==p["sha256"]
                with fits.open(io.BytesIO(raw)) as ff:
                    x,y=map(round,p["positionXY"])
                    stamp=ff[0].data[y-7:y+8,x-7:x+8]
                    assert stamp.shape==(15,15)
                    finite=stamp[np.isfinite(stamp)]
                    unique=int(len(np.unique(finite)))
                    rows.append(dict(target=target["target"],tile=tile,file=p["file"],
                                     positionXY=p["positionXY"],pixels=225,finitePixels=len(finite),
                                     uniqueFiniteValues=unique,zeros=int(np.count_nonzero(finite==0)),
                                     constantValue=float(finite[0]) if unique==1 else None,
                                     allFiniteAndNonconstant=(len(finite)==225 and unique>1)))
    assert len(rows)==18
    failures=[r for r in rows if not r["allFiniteAndNonconstant"]]
    assert sum(r["tile"]=="LMC_c38_T04" for r in failures)==3
    result=dict(schema="BKL046_DEMCELS_STIS_PN_ACTUAL_PIXEL_SUPPORT_V1",acquisitionSha256=INVENTORY,
                allFiniteNonconstantCoreTilesQualifyPsf=False,rows=rows)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
