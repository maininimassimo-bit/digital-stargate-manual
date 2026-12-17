"""Extract the published NB_659 segment vectors and check the exposure mapping."""
from hashlib import file_digest
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
PINS = {
    "drew2014.pdf": "005e6da01b1fabedd4454cc307be366c851b3aea26fbb1852600341bd9dd3ccf",
    "ha-full.fz": "e6f772533992da71b11343e85ce339ac46932a70d7eb130035c8975149573420",
}
CCD_MAP = {85:25,86:26,87:27,88:28,93:29,94:30,95:31,96:32}
COLORS = {(0.,1.,1.):"A",(0.,0.,1.):"B",(0.,1.,0.):"C",(1.,0.,0.):"D",(0.,0.,0.):"mean"}
THROUGHPUT = {"A":98.64,"B":103.38,"C":99.74,"D":99.49}
MEAN_CHECKS = [(6546.3,.700),(6561.4,.915),(6591.5,.962),(6676.4,.018)]


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(base, name):
    path = base / name
    with path.open("rb") as stream:
        need(file_digest(stream,"sha256").hexdigest()==PINS[name],"SOURCE:"+name)
    return path


def main(runtime, assets):
    import pdfplumber
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits

    with pdfplumber.open(pinned(HERE,"drew2014.pdf"),pages=[9]) as p:
        page = p.pages[0]
        horizontal = [r for r in page.lines if 68 < r["x0"] < 69 and 281 < r["x1"] < 283
                      and 165 < r["top"] < 310 and r["top"] == r["bottom"]]
        need(len(horizontal)==2,"Y_AXES")
        y_max,y_zero = sorted(line["top"] for line in horizontal)
        ticks = sorted(r["x0"] for r in page.lines if 70 < r["x0"] < 280
                       and r["x0"]==r["x1"] and abs(r["bottom"]-y_zero)<.01 and 2.7<y_zero-r["top"]<2.8)
        need(len(ticks)==15 and all(14.1 < b-a < 14.4 for a,b in zip(ticks,ticks[1:])),
             "X_AXIS_TICKS")
        curves = {}
        for path in page.curves:
            color = path["stroking_color"]
            if color not in COLORS or not (len(path["pts"]) > 40 and 165<path["top"]<175):
                continue
            name = COLORS[color]
            need(name not in curves and {row[0] for row in path["path"]} == {"m","l"},"VECTOR_PATH")
            raw = np.asarray(path["pts"])
            x = 6460+(raw[:,0]-ticks[0])*(6740-6460)/(ticks[-1]-ticks[0])
            y = (y_zero-raw[:,1])/(y_zero-y_max)
            need((np.diff(x)>0).all() and (y>=0).all() and (y<=1).all(),"VECTOR_DATA")
            area = float(np.trapezoid(y,x))
            if name in THROUGHPUT:
                need(abs(area-THROUGHPUT[name]) < .02,"TABLE_TWO_AREA")
            else:
                need(all(abs(float(np.interp(w,x,y))-v)<.002 for w,v in MEAN_CHECKS),
                     "TABLE_THREE_ANCHOR_TRANSMISSION")
            curves[name] = dict(points=np.column_stack((x,y)).tolist(), integratedAngstrom=area,
                                transmissionAtHalpha=float(np.interp(6562.8,x,y)))
        need(set(curves)==set(COLORS.values()),"CURVE_ROSTER")

    with fits.open(pinned(assets,"ha-full.fz")) as exposure:
        head=exposure[0].header
        index = {name:exposure.index_of(f"ESO_CCD_#{name}") for name in CCD_MAP}
        slot = head["ESO INS FILT1 NO"]
        need(head["FILTER"]==head["ESO INS FILT1 NAME"]=="NB_659"
             and head["ESO INS FILT1 ID"]=="PS30" and 7<=slot<=12 and index==CCD_MAP,
             "CCD_FILTER_MAGAZINE_OR_ORDER")
        mapping = dict(date=head["DATE-OBS"],slot=slot,magazine="B",segment="C",
                       ccdNumbersInPublishedLayout=index)
    return dict(schema="BKL046_NB659_SEGMENT_VECTOR_V1",pins=PINS,pageNumber=9,
                figure=9,mapping=mapping,curves=curves,
                segmentCCentralWavelengthAngstrom=dict(center=6582.8,mean=6591.9,corner=6599.8),
                localExposureThroughputMeasured=False)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2,allow_nan=False))
