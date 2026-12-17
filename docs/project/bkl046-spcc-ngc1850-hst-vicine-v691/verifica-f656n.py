"""Check whether the bright single-band HST peak recurs as a compact source."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

ENGINE="a5d074418e6358a2c7d0326e1c0c0fd144eaf6423fa47f199bb17a9bba29f5b2"
RESULT="8eeeec9f8ade1b010dc6a03f1744b2a8bfdaae8839ca10afc6d4f40237e7e7cf"
INPUTS=(
    ("2010","BKL046-SPCC-WFC3-conteggi-v667/ibch01ttq_flt.fits",
     "b11dcfba1b3908f5a2a34fc205cc4538e88661d175bd36c1c906b62eae95392f"),
    ("2015","BKL046-SPCC-NGC1850-ripetizioni-v672/icza01b0q-flc.fits",
     "78a7fbd2fe5ba5a66fc9ce11b318fab947f7b1eb6ccefe1fc3189b0250895451"),
    ("2015","BKL046-SPCC-NGC1850-ripetizioni-v672/icza01b7q-flc.fits",
     "9bed3e0d14dd593cd1ecbdecff1004d91d8011bb7edf12e1f6d8ee5b3e1c4606"),
    ("2015","BKL046-SPCC-NGC1850-ripetizioni-v672/icza01bbq-flc.fits",
     "366111206bad8e70c42c4bbf0ebe48e9e57e109f567946b8f3775a6b9cc11a80"),
)


def checked(path,pin):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=pin:
            raise ValueError(f"Hash mismatch: {path.name}")
    return path


def probe(root,record,offset,ns):
    year,path,pin=record
    with fits.open(checked(root/path,pin),memmap=False) as data:
        h=data[0].header
        if h["FILTER"]!="F656N":
            raise ValueError("Unexpected filter")
        sci,=[k for k in data if k.name=="SCI" and k.header["CCDCHIP"]==2]
        trans=WCS(sci.header,fobj=data)
        ra,dec=ns["coordinate"](Time((h["EXPSTART"]+h["EXPEND"])/2,format="mjd").jyear)
        sky=[ra+offset[0]/(3600*np.cos(np.deg2rad(dec))),dec+offset[1]/3600]
        xy,tx=trans.all_world2pix([sky,[ra,dec]],0,quiet=True)
        if not np.all(np.isfinite([xy,tx])):
            raise ValueError("Non-finite WCS")
        origin=np.rint(xy).astype(int)-9
        x,y=origin
        sl=np.s_[y:y+19,x:x+19]
        array,err,dq=sci.data[sl],data["ERR",sci.ver].data[sl],data["DQ",sci.ver].data[sl]
        ok=(dq==0)&np.isfinite(array)&np.isfinite(err)&(err>0)
        if array.shape!=(19,19):
            raise ValueError("Predicted position outside chip")
        j,i=np.mgrid[:19,:19]
        loc=xy-origin
        centers=np.argwhere(np.hypot(i-loc[0],j-loc[1])<=2.25)
        trials=[]
        for yy,xx in centers:
            v=ns["measurements"](array,err,ok,float(xx),float(yy))
            if v is not None:
                sky_radius=np.hypot(i-xx,j-yy)
                bg=np.median(array[ok&(sky_radius>=3)&(sky_radius<=5)])
                peak_fraction=float((array[yy,xx]-bg)/v[0]) if v[0]>0 else None
                trials.append(dict(xy=[int(x+xx),int(y+yy)],signal=v[0],sigma=v[1],
                                   snr=v[2],peakFraction=peak_fraction))
        rr=np.hypot(i-loc[0],j-loc[1])
        return dict(year=year,rootname=h["ROOTNAME"],exposureSeconds=h["EXPTIME"],
                    position=xy.tolist(),gaiaPositionPixels=tx.tolist(),searchRadiusPixels=2.25,
                    flaggedPixelsInSearch=int(np.count_nonzero((rr<=2.25)&(dq!=0))),
                    validApertures=len(trials),best=max(trials,key=lambda t:t["snr"]) if trials else None)


def main(root,work):
    ns=dict(__name__="finder",np=np)
    exec(compile(checked(work/"cerca-vicine.py",ENGINE).read_bytes(),"cerca-vicine.py","exec"),ns)
    result=json.loads(checked(work/"riscontro.json",RESULT).read_bytes())
    unmatched=[p for p in result["images"]["F656N"]["candidates"] if p["relativeToTargetAperture"]>1]
    candidate,=unmatched
    offset=candidate["offsetArcsec"]
    print(json.dumps(dict(schema="BKL046-HST-F656N-repeat-v691",candidate=candidate,
                          exposures=[probe(root,record,offset,ns) for record in INPUTS],
                          scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[3])
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]),Path(sys.argv[2]))
