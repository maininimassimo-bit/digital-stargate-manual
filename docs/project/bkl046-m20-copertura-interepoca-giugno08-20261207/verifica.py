"""Test whether an additional 2018 ZTF visit repairs inter-year M20 support."""

import ast
import csv
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import runpy
import sys


REF = "20180608415486"
LEAF = REF + "-sciimg-1100.fits"
URL = ("https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/2018/0608/415486/"
       "ztf_20180608415486_000282_zr_c08_o_q1_sciimg.fits"
       "?center=269.8416837542%2C-24.6847858830&size=1100arcsec&gzip=false")
SCI = "45e8d4af1a07a0ad44c17ab34c7813f0b6bae23f787952268757ef92dbe71543"
MASK = "d918e94221ac23b591345540017655ccd497a2598779c2991ac2c8de29cfb53f"
DRIVER = "BKL046-M20-ZTF-VPHAS-Confronto-Diffuso-20261207/confronta.py"
PARENT = "BKL046-M20-ZTF-VPHAS-Confronto-Diffuso-20261207/riscontro.json"
WIDTH = "BKL046-ZTF-M20-PS1-PSF-20261207/misura.py"
CAT = "BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207/ps1.csv"
ASTROMETRY = "BKL046-ZTF-M20-PS1-Controllo-Astrometrico-20261207/riscontro.json"
ROSTER = "BKL046-ZTF-M20-Coppia-Indipendente-20261207/roster.csv"
ALIGN = "BKL046-ZTF-Flat-Substitution-20261207/misura.py"
PINS = {
    DRIVER: "97624863616ff82c8d1a677d89b4988751eeddee766306635b86dad6520b7a05",
    PARENT: "2cacc099c2166ff09e66f4514824aee4726dfc3d01a732ce28c20cee5f9a1475",
    WIDTH: "3b8631cbc9c986ec55d6db4dcd4bb630a5f3c335f459ace806d43da28c7ccce6",
    CAT: "f1c3587bc33f4c4614dde2f6bafeae09d9a9f1177eaed95d178c49966af645c8",
    ASTROMETRY: "e2445ee5900e8b7a49798226bd1b9458ebc6e52a1bd4e4ece6c52145914ae311",
    ROSTER: "9cced7aaba93aa1500bfa69ccc68d13355d7f78793eacb89f7c7810d881ffcb2",
    ALIGN: "596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca",
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, digest):
    data = path.read_bytes()
    need(sha256(data).hexdigest()==digest,str(path))
    return data


def main(root, work, assets, archive, candidate):
    read = lambda name:pinned(root/name,PINS[name])
    source=read(DRIVER).decode("utf-8-sig")
    previous=json.loads(read(PARENT))
    roster=[row for row in csv.DictReader(StringIO(read(ROSTER).decode("utf-8-sig")))
            if row["filefracday"]==REF and row["ccdid"]=="8" and row["qid"]=="1"]
    need(len(roster)==1,"METADATA_ROW")
    row=roster[0]
    need(row["infobits"]=="0" and row["filtercode"]=="zr" and int(row["field"])==282
         and float(row["exptime"])==30 and float(row["seeing"])<=3.3 and float(row["airmass"])<=2.2,
         "FROZEN_METADATA_SCREEN")
    ids={row["id"] for row in json.loads(read(ASTROMETRY))["result"]["stars"]}
    cat=[row for row in csv.DictReader(StringIO(read(CAT).decode("utf-8-sig"))) if row["objID"] in ids]
    need(len(cat)==len(ids)==111,"STAR_HANDOFF")
    parts=[body for body in ast.walk(ast.parse(read(WIDTH))) if isinstance(body,ast.FunctionDef)
           and body.name in ("aperture_fraction","shape")]
    need(len(parts)==2,"STAR_CODE")
    measure=compile(ast.Module(body=parts,type_ignores=[]),str(root/WIDTH),"exec")
    read(ALIGN)
    align=runpy.run_path(str(root/ALIGN))["offset_from_wcs"]
    output={}

    def extend(np, tools, sky, common, bands, flux, visits, sampler, shassa_bytes):
        from astropy.coordinates import SkyCoord
        from astropy.wcs.utils import proj_plane_pixel_scales
        fits,WCS=tools["fits"],tools["WCS"]
        image_bytes=pinned(candidate/LEAF,SCI)
        mask_bytes=pinned(archive/"BKL046-M20-Nuove-Visite-Giugno-20261207"/(REF+"-mskimg-1100.fits"),MASK)
        with fits.open(BytesIO(image_bytes),memmap=False) as ff, fits.open(BytesIO(mask_bytes),memmap=False) as mf:
            ff.verify("exception")
            mf.verify("exception")
            image,h=ff[0].data,ff[0].header
            mask,m=mf[0].data,mf[0].header
            expected=f"ztf_{REF}_000282_zr_c08_o.fits"
            need(h["ORIGNAME"]==m["ORIGNAME"]==expected and h["FILTER"]=="ZTF_r"
                 and h["EXPTIME"]==30 and h["CCDID"]==8 and h["QID"]==1
                 and mask.dtype.kind in "ui" and abs(h["OBSJD"]-m["OBSJD"])<1e-8
                 and abs(h["OBSJD"]-float(row["obsjd"]))<1e-7,"FITS_IDENTITY")
            x0,y0,error=align(m,h,image.shape,WCS,np)
            dq=mask[y0:y0+image.shape[0],x0:x0+image.shape[1]]
            need(image.shape==dq.shape and error<=0.001,"MASK_WCS")
            projection=WCS(h).celestial
            local=dict(np=np,proj_plane_pixel_scales=proj_plane_pixel_scales,need=need)
            exec(measure,local)
            widths=[]
            rejections={}
            for star in cat:
                coord=SkyCoord(float(star["raMean"]),float(star["decMean"]),unit="deg")
                shape,reason=local["shape"](image,projection,coord,
                    lambda u,v:(dq[v,u].astype(np.uint16)&(65535^2050))==0)
                if reason:
                    rejections[reason]=rejections.get(reason,0)+1
                else:
                    widths.append(shape["momentGaussianEquivalentFwhmArcsec"])
            need(len(widths)>=40,"PSF_SUPPORT")
            quantiles=np.percentile(widths,[10,50,90]).tolist()
            need(quantiles[1]<4,"NO_DECONVOLUTION")
            scale=float(np.sqrt(np.prod(proj_plane_pixel_scales(projection))))*3600
            x,y=projection.world_to_pixel(sky)
            finite=np.isfinite(x)&np.isfinite(y)
            u=np.rint(np.where(finite,x,0)).astype(int)
            v=np.rint(np.where(finite,y,0)).astype(int)
            inside=finite&(u>=0)&(u<image.shape[1])&(v>=0)&(v<image.shape[0])
            new=np.isfinite(sampler(np,image,dq,u,v,inside,scale,quantiles[1]/2.3548200450309493/scale))

        e18=np.array([visit.startswith("2018") for visit in visits])
        need(e18.sum()==8 and (~e18).sum()==10 and REF not in visits,"UNCHANGED_ROSTER")
        old=np.isfinite(flux[e18]).sum(axis=0)
        other=np.isfinite(flux[~e18]).sum(axis=0)
        after=old+new
        support=common & np.all(np.isfinite(np.stack(bands)),axis=0)
        with fits.open(BytesIO(gzip.decompress(shassa_bytes))) as ff:
            data,header=ff[0].data,ff[0].header
            need(header["BUNIT"]=="dR","SHASSA_UNIT")
            x,y=WCS(header,fix=False).celestial.world_to_pixel(sky[:,12])
            slots={}
            for i,(a,b) in enumerate(zip(x,y,strict=True)):
                if np.isfinite([a,b]).all():
                    u,v=round(a),round(b)
                    if 0<=u<data.shape[1] and 0<=v<data.shape[0] and np.isfinite(data[v,u]):
                        slots[i]=(u,v)

        def describe(mask):
            current=support&mask
            cells=current.sum(axis=1)>=20
            keys={slots[i] for i in np.flatnonzero(cells) if i in slots}
            values=dict(cells=int(cells.sum()),shassaPixels=len(keys),samples=int(current[cells].sum()))
            return values,keys

        panels={"combinedTwo":(old+other>=2,after+other>=2),
                "oneEachYear":((old>=1)&(other>=1),(after>=1)&(other>=1)),
                "twoEachYear":((old>=2)&(other>=2),(after>=2)&(other>=2)),
                "2018Two":(old>=2,after>=2)}
        for label,(before_mask,after_mask) in panels.items():
            baseline,keys=describe(before_mask)
            extended,more=describe(after_mask)
            need(keys<=more,"COVERAGE_DECREASE")
            output[label]=dict(baseline=baseline,extended=extended,addedShassaPixels=sorted(more-keys),
                               meetsFrozenThreshold=extended["shassaPixels"]>=250)
        output["qualification"]=dict(usableStars=len(widths),psfEquivalentFwhmQuantilesArcsec=quantiles,
            rejections=rejections,scienceWcsMaskTranslation=[x0,y0],maxWcsErrorArcsec=error,
            zeroPoint=float(h["MAGZP"]),frozenArchiveSeeingArcsec=float(row["seeing"]))
    hook="            metrics=evaluate(np,xs,ys,kept,slot,shassa,bands,flux,grey,usable,ids)"
    need(source.count(hook)==1,"DIFFUSE_INTERFACE")
    source=source.replace(hook,hook+"\n            extend(np,tools,sky,common,bands,flux,ids,sample,reference)")
    scope=dict(__name__="m20_new_epoch_visit",extend=extend)
    exec(compile(source,str(root/DRIVER),"exec"),scope)
    actual=scope["main"](root,work,assets,archive)
    need(actual==previous and output["combinedTwo"]["baseline"]["shassaPixels"]==252
         and output["oneEachYear"]["baseline"]["shassaPixels"]==247,"BASELINE_REPLAY")
    return dict(schema="BKL046_M20_4ARCSEC_INTEREPOCH_JUNE08_V1",pins=PINS,
                reference=REF,scienceUrl=URL,scienceSha256=SCI,maskSha256=MASK,
                result=output,photometricComparisonRun=False,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(*(Path(arg) for arg in sys.argv[1:6]))
    with Path(sys.argv[6]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")