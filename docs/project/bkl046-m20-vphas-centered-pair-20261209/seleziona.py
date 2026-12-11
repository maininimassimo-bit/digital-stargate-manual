import csv
from hashlib import file_digest
import json
from pathlib import Path
import sys

from astropy.coordinates import FK5, SkyCoord
from astropy.time import Time
import astropy.units as u
import numpy as np


def pinned(path,want):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==want
    return path


def polygon_mask(ra,dec,region):
    head="UNION J2000 ("
    assert region.startswith(head) and region.endswith(")")
    nodes=region[len(head):-1].strip().split("POLYGON J2000 ")
    assert len(nodes)==33 and not nodes[0]
    support=np.zeros(ra.shape,dtype=bool)
    for part in nodes[1:]:
        v=np.asarray([float(x) for x in part.split()]).reshape(4,2)
        edges=np.roll(v,-1,axis=0)-v
        cross=edges[:,0,None]*(dec-v[:,1,None])-edges[:,1,None]*(ra-v[:,0,None])
        support|=(cross>=0).all(axis=0)|(cross<=0).all(axis=0)
    return support


def main(work,out):
    csv_file=pinned(work/"risposta.csv","da26c95165053960e081367355fd614d29fffd48f1812ecd4b8314ffd8ba68c3")
    with csv_file.open(newline="",encoding="utf-8-sig") as stream:
        rows=list(csv.DictReader(stream))
    assert len(rows)==len({r["dp_id"] for r in rows})==9
    center=SkyCoord(270.675,-22.971666666666668,unit="deg")
    axis=np.linspace(-450,450,129)
    x,y=np.meshgrid(axis,axis)
    samples=center.spherical_offsets_by(np.r_[0,x.ravel()]*u.arcsec,np.r_[0,y.ravel()]*u.arcsec)
    j2000=samples.transform_to(FK5(equinox=Time("J2000")))
    masks={r["dp_id"]:polygon_mask(j2000.ra.deg,j2000.dec.deg,r["s_region"]) for r in rows}
    pairs=[]
    for a in (row for row in rows if row["filter"]=="NB_659"):
        for b in (row for row in rows if row["filter"]=="r_SDSS"):
            elapsed=abs(float(a["t_min"])-float(b["t_min"]))*1440
            if elapsed>115:
                continue
            common=masks[a["dp_id"]]&masks[b["dp_id"]]
            pairs.append(dict(ha=a["dp_id"],r=b["dp_id"],minutes=elapsed,commonCenter=bool(common[0]),commonGrid=int(common[1:].sum())))
    pairs.sort(key=lambda r:(-r["commonGrid"],not r["commonCenter"],r["minutes"],r["ha"],r["r"]))
    report=dict(schema="BKL046_M20_VPHAS_CENTERED_GEOMETRY_V1",samples=129**2,rows=len(rows),pairs=pairs,
                productSupport={r["dp_id"]:dict(center=bool(masks[r["dp_id"]][0]),grid=int(masks[r["dp_id"]][1:].sum()))
                                for r in rows})
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,indent=2,sort_keys=True)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
