import csv
from hashlib import file_digest
import gzip
import json
from pathlib import Path
import runpy
import sys

from astropy.coordinates import FK5,SkyCoord
from astropy.time import Time
import numpy as np


def pinned(path,want):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==want,path.name
    return path


def main(root,work,out):
    base=root/"BKL046-M20-VPHAS-Centro-Catalografico-20261209"
    selection=runpy.run_path(str(pinned(base/"seleziona.py","18f9df8ea45f03df27b06ce487ba1ac6801bcb8884a751f534e46dd77b4a4f77")))
    conf=root/"BKL046-M20-VPHAS-Confidenza-Centro-20261209"/"campioni.csv.gz"
    conf=pinned(conf,"748873203cd7a2a0e2c4a33c8b715e63549ddbA96149115a0b4369e0bf75556a".lower())
    with gzip.open(conf,"rt",newline="") as stream:
        rows=[r for r in csv.DictReader(stream) if r["group"]=="field"]
    assert [int(r["gridIndex"]) for r in rows]==list(range(129**2))
    sky=SkyCoord([float(r["raDeg"]) for r in rows],[float(r["decDeg"]) for r in rows],unit="deg")
    sky=sky.transform_to(FK5(equinox=Time("J2000")))
    good=np.asarray([r["ha_fourFinite"]==r["r_fourFinite"]=="1" and min(int(r[f"{role}_conf{i}"])
                      for role in ("ha","r") for i in ("00","01","10","11"))>=90 for r in rows])
    assert good.sum()==11489
    i_rows=pinned(work/"risposta.csv","153477371b5d7fd40dd3460fe4f260781f71fd97d547b0f40a9651976842dfb8")
    with i_rows.open(encoding="utf-8-sig",newline="") as stream:
        candidates=list(csv.DictReader(stream))
    assert len(candidates)==3 and all(c["filter"]=="i_SDSS" for c in candidates)
    original=pinned(base/"risposta.csv","da26c95165053960e081367355fd614d29fffd48f1812ecd4b8314ffd8ba68c3")
    with original.open(encoding="utf-8-sig",newline="") as stream:
        old={r["dp_id"]:r for r in csv.DictReader(stream)}
    ref="ADP.2016-08-09T11:09:49.553"
    entries=[]
    for row in candidates:
        mask=selection["polygon_mask"](sky.ra.deg,sky.dec.deg,row["s_region"])
        gap=abs(float(row["t_min"])-float(old[ref]["t_min"]))*1440
        entries.append(dict(product=row["dp_id"],minutesFromR=gap,grid=int(mask.sum()),pairedQuality90=int((mask&good).sum()),
                            eligible=gap<=115))
    eligible=sorted((r for r in entries if r["eligible"]),key=lambda r:(-r["pairedQuality90"],r["minutesFromR"],r["product"]))
    assert len(eligible)==2
    report=dict(schema="BKL046_M20_VPHAS_I_SELECTION_V1",candidates=entries,selected=eligible[0]["product"],
                pairedQualityReferenceSamples=int(good.sum()),selectionCriterion="largest overlap with fixed Halpha/r DQ90 support, then closest date")
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,indent=2,sort_keys=True)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
