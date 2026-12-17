"""Verify one public ZTF 2019 candidate against its WCS-aligned quality mask."""

import ast
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys


REF="20190828201470"
ASSETS={
    "sciimg":("20190828201470-sciimg-1100.fits.gz","79d8bb71b1ef088f9039224037ce1473a2c5afa90552cb4c3aa6b7e4c2be7e8c",True),
    "mskimg":("20190828201470-mskimg-1100.fits","9f298b6ddc3c60ebf3dbf3714a4800d22437c3835d9d7f9ee1dbd2a7122c8a6b",False),
}


def main(root, folder):
    sys.path.insert(0,str(root/"BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS
    from astropy.wcs.utils import proj_plane_pixel_scales
    from contextlib import ExitStack

    def need(ok,reason):
        if not ok:
            raise ValueError(reason)
    def read(path, pin):
        raw=path.read_bytes()
        need(sha256(raw).hexdigest()==pin,str(path))
        return raw

    align=root/"BKL046-ZTF-Flat-Substitution-20261207/misura.py"
    read(align,"596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca")
    offset=runpy.run_path(str(align))["offset_from_wcs"]
    meta=read(folder/"metadati-2019.csv","a5e6e83b93853b10cd0814db1711d36102524f3c247aff71a78cc3cff2ff2c39")
    matches=[r for r in csv.DictReader(StringIO(meta.decode("utf8"))) if r["filefracday"]==REF]
    need(len(matches)==1,"METADATA_ROW")
    data=matches[0]
    prev=read(root/"BKL046-ZTF-M20-PS1-Controllo-Astrometrico-20261207/riscontro.json",
              "e2445ee5900e8b7a49798226bd1b9458ebc6e52a1bd4e4ece6c52145914ae311")
    cat=read(root/"BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207/ps1.csv",
             "f1c3587bc33f4c4614dde2f6bafeae09d9a9f1177eaed95d178c49966af645c8")
    keys={r["id"] for r in json.loads(prev)["result"]["stars"]}
    stars=[r for r in csv.DictReader(StringIO(cat.decode("utf-8-sig"))) if r["objID"] in keys]
    need(len(keys)==len(stars)==111,"STAR_ROSTER")
    source=root/"BKL046-ZTF-M20-PS1-PSF-20261207/misura.py"
    code=read(source,"3b8631cbc9c986ec55d6db4dcd4bb630a5f3c335f459ace806d43da28c7ccce6")
    nodes=[n for n in ast.walk(ast.parse(code)) if isinstance(n,ast.FunctionDef)
           and n.name in ("aperture_fraction","shape")]
    need(len(nodes)==2,"STAR_CODE")
    scope=dict(np=np,proj_plane_pixel_scales=proj_plane_pixel_scales,need=need)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),"exec"),scope)

    downloaded={}
    with ExitStack() as stack:
        frames={}
        for role,(name,pin,zipped) in ASSETS.items():
            raw=read(folder/name,pin)
            frame=stack.enter_context(fits.open(folder/name,memmap=False))
            frame.verify("exception")
            frames[role]=frame[0]
            compressed="true" if zipped else "false"
            center="269.8416837542,-24.6847858830" if zipped else "269.8416837542%2C-24.6847858830"
            url=(f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/2019/0828/201470/"
                 f"ztf_{REF}_000282_zr_c08_o_q1_{role}.fits?center={center}&size=1100arcsec&gzip={compressed}")
            downloaded[role]=dict(name=name,sha256=pin,bytes=len(raw),shape=list(frame[0].data.shape),url=url)
        image,mask=frames["sciimg"],frames["mskimg"]
        h,m=image.header,mask.header
        need(h["ORIGNAME"]==m["ORIGNAME"]==f"ztf_{REF}_000282_zr_c08_o.fits"
             and abs(h["OBSJD"]-float(data["obsjd"]))<1e-7 and h["OBSJD"]==m["OBSJD"]
             and h["CCDID"]==8 and h["QID"]==1 and h["EXPTIME"]==30
             and h["FILTER"]=="ZTF_r" and mask.data.dtype.kind in "ui", "FITS_IDENTITY")
        dx,dy,error=offset(m,h,image.data.shape,WCS,np)
        dq=mask.data[dy:dy+image.data.shape[0],dx:dx+image.data.shape[1]]
        need(dq.shape==image.data.shape and error<=0.001,"MASK_WCS")
        wcs=WCS(h).celestial
        widths=[]
        for row in stars:
            coord=SkyCoord(float(row["raMean"]),float(row["decMean"]),unit="deg")
            measured,_=scope["shape"](image.data,wcs,coord,lambda u,v:(dq[v,u].astype(np.uint16)&(65535^2050))==0)
            if measured is not None:
                widths.append(measured["momentGaussianEquivalentFwhmArcsec"])
        need(len(widths)>=40,"PSF_SUPPORT")
        return dict(ref=REF,products=downloaded,maxWcsErrorArcsec=float(error),nativeOffset=[dx,dy],
                    magZP=float(h["MAGZP"]),usableStars=len(widths),
                    fwhmEquivalentArcsec=np.percentile(widths,[10,50,90]).tolist(),
                    eligibleNominalFourArcsec=np.median(widths).item()<4,pairedCoverageEvaluated=False)


if __name__=="__main__":
    print(json.dumps(main(*(Path(arg) for arg in sys.argv[1:])),indent=2,sort_keys=True))