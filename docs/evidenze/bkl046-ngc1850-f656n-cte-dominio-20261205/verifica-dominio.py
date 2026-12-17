"""Measure the scope of the published CTE input bins on the archived NGC 1850 FLT."""
from hashlib import file_digest
import json
from pathlib import Path
import sys
import warnings

HERE=Path(__file__).parent
ROOT=HERE.parent
ENGINE=ROOT/"BKL046-NGC1850-F656N-flussi-ripetuti-v699"/"misura-flussi.py"
ENGINE_PIN="bd7d62f868ae30fe90f17fa3df8c9595c8a013958a25c49dd3370d6a8abaad50"
DARK_PIN="0d2a1ba77ffa24fa4b1fe5680014b7b16d99e370f47add325bc76b8f7270712a"
PAM_PIN="a5738b6cad94ac6fa69aa38c8f610808454464762be9a84d9bac795a3f974b14"
DOCUMENTED_BINS=((.1,.5),(1,3),(7,10),(12,12.5),(13,15),(20,25),(30,35),(40,45))


def pinned(path, digest):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=digest:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def main():
    runtime,out=sys.argv[1:]
    sys.path.insert(0,runtime)
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS

    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    code=pinned(ENGINE,ENGINE_PIN).read_text(encoding="utf-8")
    scope=dict(__name__="ngc1850_cte_domain",np=np,fits=fits,Time=Time,WCS=WCS)
    exec(compile(code,str(ENGINE),"exec"),scope)
    catalogue=ROOT/"BKL046-SPCC-WFC3-conteggi-v667/ngc1850-gaia-asu.tsv"
    ids,stars=scope["catalogue"](catalogue)
    pam=fits.getdata(pinned(ROOT/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",PAM_PIN))
    path,key=scope["FITS"]["2010"]
    with fits.open(pinned(ROOT/path,key),memmap=True) as early, \
         fits.open(pinned(HERE/"55515589i_drk.fits",DARK_PIN),memmap=True) as dark:
        head=early[0].header
        sci,=(h for h in early if h.name=="SCI" and h.header["CCDCHIP"]==2)
        reference,=(h for h in dark if h.name=="SCI" and h.header["CCDCHIP"]==2)
        if (head["DARKFILE"]!="iref$55515589i_drk.fits" or head["DARKCORR"]!="COMPLETE" or
                head["FLASHDUR"]!=0 or head["PCTECORR"]!="OMIT" or dark[0].header["FILETYPE"]!="DARK"):
            raise ValueError("Detector calibration does not match the fixed reference")
        if reference.header["LTV1"]!=0 or reference.header["LTV2"]!=0:
            raise ValueError("Unexpected dark reference origin")
        x0,y0=-int(sci.header["LTV1"]),-int(sci.header["LTV2"])
        h,w=sci.shape
        sci0=np.asarray(sci.data)
        dq=early["DQ",sci.ver].data
        dk=reference.data[y0:y0+h,x0:x0+w]*head["DARKTIME"]
        dk_dq=dark["DQ",reference.ver].data[y0:y0+h,x0:x0+w]
        if dk.shape != (h,w) or dk_dq.shape!=dk.shape:
            raise ValueError("Reference crop differs")
        earlier=scope["load"](ROOT,"2010",ids,stars,pam)[1]
        later=scope["load"](ROOT,"2015-c",ids,stars,pam)[1]
        shared=sorted(sid for sid in earlier.keys()&later.keys() if 3 in earlier[sid] and 3 in later[sid])
        if len(shared)!=23:
            raise ValueError("Reference paired support differs")
        rows=[]
        for sid in shared:
            value=earlier[sid][3]
            x,y=value["xy"]
            lo_x,lo_y=int(round(x))-11,int(round(y))-11
            yy,xx=np.mgrid[lo_y:lo_y+23,lo_x:lo_x+23]
            radius=np.hypot(xx-x,yy-y)
            valid=(radius>=7)&(radius<=10)&(dq[yy,xx]==0)&(dk_dq[yy,xx]==0)
            valid &= np.isfinite(sci0[yy,xx])&np.isfinite(dk[yy,xx])
            if valid.sum()<.8*np.count_nonzero((radius>=7)&(radius<=10)):
                raise ValueError("Annulus support below frozen floor")
            sky=float(np.median(sci0[yy,xx][valid]))
            dark_e=float(np.median(dk[yy,xx][valid]))
            total=float(np.median(sci0[yy,xx][valid]+dk[yy,xx][valid]))
            rows.append(dict(skyElectronsPerPixel=sky,darkElectronsPerPixel=dark_e,totalElectronsPerPixel=total,
                             matchedPublishedBins=[list(pair) for pair in DOCUMENTED_BINS if pair[0]<=total<=pair[1]],
                             apertureElectronsWithPam=value["rate"]*head["EXPTIME"]))
        darktime=head["DARKTIME"]
    def summary(key):
        a=[r[key] for r in rows]
        return dict(minimum=min(a),median=float(np.median(a)),maximum=max(a))
    report=dict(schema="BKL046_NGC1850_EARLY_F656N_EMPIRICAL_CTE_DOMAIN_V1",
                archiveExposure="ibch01ttq",darkReferenceSha256=DARK_PIN,darkTimeSeconds=darktime,
                archivedPhotometricPairCount=len(rows),photometryMethodSha256=ENGINE_PIN,
                sky=summary("skyElectronsPerPixel"),dark=summary("darkElectronsPerPixel"),
                skyPlusDark=summary("totalElectronsPerPixel"),aperture=summary("apertureElectronsWithPam"),
                countInPublishedBackgroundBins=sum(bool(r["matchedPublishedBins"]) for r in rows),
                rows=rows,calibrationFilter="F502N",targetFilter="F656N",
                cteCorrectedPhotometryProduced=False,scientificClosures=0)
    with Path(out).open("x",encoding="utf-8",newline="\n") as result:
        json.dump(report,result,sort_keys=True,indent=2,allow_nan=False)
        result.write("\n")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"}),flush=True)


if __name__=="__main__":
    main()