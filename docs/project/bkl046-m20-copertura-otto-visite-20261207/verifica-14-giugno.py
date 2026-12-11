"""Verify the additional June science crop and its complete archive mask."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys


REF="20180614335972"
BASE=f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/2018/0614/335972/ztf_{REF}_000282_zr_c08_o_q1"
ASSETS={
    "science":(REF+"-sciimg-1100.fits","42dd0c15c2c47b37333ece851f0b97bb2ca8c5bda30683dde58cb59c6cbcf7cd",
               BASE+"_sciimg.fits?center=269.8416837542%2C-24.6847858830&size=1100arcsec&gzip=false"),
    "mask":(REF+"-mskimg-full.fits","ba00715ae0b2d347a0a7496068d39cdb588e53086b2a24250b4d52e6f02d9ec0",
            BASE+"_mskimg.fits"),
}
ALIGN="BKL046-ZTF-Flat-Substitution-20261207/misura.py"
ALIGN_PIN="596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca"


def main(root,images):
    sys.path.insert(0,str(root/"BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    align=root/ALIGN
    if sha256(align.read_bytes()).hexdigest()!=ALIGN_PIN:
        raise ValueError("ALIGN_PIN")
    offset=runpy.run_path(str(align))["offset_from_wcs"]
    expected=f"ztf_{REF}_000282_zr_c08_o.fits"
    arrays={}
    products={}
    for role,(name,digest,url) in ASSETS.items():
        raw=(images/name).read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("SOURCE:"+role)
        with fits.open(BytesIO(raw),memmap=False) as ff:
            ff.verify("exception")
            data,head=ff[0].data,ff[0].header
            if head["ORIGNAME"]!=expected or head["FILTERID"]!=2:
                raise ValueError("FITS_IDENTITY:"+role)
            arrays[role]=data,head
            products[role]=dict(name=name,sha256=digest,bytes=len(raw),shape=list(data.shape),url=url)
    image,h=arrays["science"]
    mask,m=arrays["mask"]
    if h["CCDID"]!=8 or h["QID"]!=1 or h["FILTER"]!="ZTF_r" or h["EXPTIME"]!=30. or \
       abs(h["OBSJD"]-m["OBSJD"])>1e-8 or mask.shape!=(3080,3072) or mask.dtype.kind not in "ui":
        raise ValueError("CANDIDATE_IDENTITY")
    x,y,deviation=offset(m,h,image.shape,WCS,np)
    window=mask[y:y+image.shape[0],x:x+image.shape[1]]
    valid=np.isfinite(image)&(window==0)
    if not valid.any() or not np.isfinite([h["MAGZP"],h["SEEING"]]).all():
        raise ValueError("CANDIDATE_SUPPORT")
    return dict(schema="BKL046_M20_ADDITIONAL_ZTF_CANDIDATE_V1",ref=REF,products=products,
                nativeOffset=[x,y],maxWcsErrorArcsec=deviation,cleanPixels=int(valid.sum()),
                archiveSeeingArcsec=float(h["SEEING"]),magZP=float(h["MAGZP"]),
                empiricalPsfMeasured=False,fourArcsecCoverageEvaluated=False,scientificClosures=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
