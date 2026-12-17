"""Verify enlarged OTF crops and measure the coverage and PSF on the frozen grid."""
import ast
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import runpy
import sys


SHAPE="BKL046-ZTF-M20-PS1-PSF-20261207/misura.py"
ALIGN="BKL046-ZTF-Flat-Substitution-20261207/misura.py"
MANIFEST="BKL046-ZTF-M20-Coppia-Indipendente-20261207/acquisizione-secondo.json"
GRID="BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207/copertura.py"
CAT="BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207/ps1.csv"
ASTROMETRY="BKL046-ZTF-M20-PS1-Controllo-Astrometrico-20261207/riscontro.json"
PINS={
    SHAPE:"3b8631cbc9c986ec55d6db4dcd4bb630a5f3c335f459ace806d43da28c7ccce6",
    ALIGN:"596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca",
    MANIFEST:"e21e9388ece6964870d58a06abd0a3294a10ced9aa4a0bc804074808d7eb287a",
    GRID:"4a7f164a0f614ac9ff94d1f59df9f7e9df3d9b2bd3f764975b86ff1ebe1ae8cd",
    CAT:"f1c3587bc33f4c4614dde2f6bafeae09d9a9f1177eaed95d178c49966af645c8",
    ASTROMETRY:"e2445ee5900e8b7a49798226bd1b9458ebc6e52a1bd4e4ece6c52145914ae311",
}
ASSETS={
    "20180731263356":("20180731263356.fits","632e43de579a35658ffa89e77bb1e45b9a35813596d9cef065ef8838e8e9e840","2018/0731/263356",1240),
    "20180519439363":("20180519439363-b.fits","18839f252e74b1b83ad0181dc8b1bf3abddf9314c9c596e7c2b0bce146753966","2018/0519/439363",1150),
}


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(path,expected):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==expected,"SOURCE:"+path.name)
    return raw


def main(root,work,assets,original):
    source=pinned(root/GRID,PINS[GRID]).decode("utf-8-sig")
    astrometry=json.loads(pinned(root/ASTROMETRY,PINS[ASTROMETRY]))
    ids={row["id"] for row in astrometry["result"]["stars"]}
    cat=[r for r in csv.DictReader(StringIO(pinned(root/CAT,PINS[CAT]).decode("utf-8-sig"))) if r["objID"] in ids]
    need(len(cat)==len(ids)==111,"STAR_HANDOFF")
    pinned(root/ALIGN,PINS[ALIGN])
    align=runpy.run_path(str(root/ALIGN))["offset_from_wcs"]
    known=json.loads(pinned(root/MANIFEST,PINS[MANIFEST]))["rows"]
    products={(row["ref"],row["role"]):row for row in known if row["ccd"]==8 and row["status"]=="VERIFIED"}
    tree=ast.parse(pinned(root/SHAPE,PINS[SHAPE]))
    parts=[body for body in ast.walk(tree) if isinstance(body,ast.FunctionDef)
           and body.name in ("aperture_fraction","shape")]
    need(len(parts)==2,"SHAPE_MEASUREMENT_INTERFACE")
    decoded=compile(ast.Module(body=parts,type_ignores=[]),str(root/SHAPE),"exec")
    results={}

    def compare(np,tools,sky,positions):
        from astropy.coordinates import SkyCoord
        from astropy.wcs.utils import proj_plane_pixel_scales
        fits,WCS=tools["fits"],tools["WCS"]
        namespace=dict(np=np,proj_plane_pixel_scales=proj_plane_pixel_scales,need=need)
        exec(decoded,namespace)
        for ref,(leaf,digest,date,size) in ASSETS.items():
            raw=pinned(assets/leaf,digest)
            rows={role:products[ref,role] for role in ("scienceCutout","mask")}
            arrays={}
            for key,body in (("current",raw), *((role,pinned(original/row["file"],row["sha256"]))
                                                 for role,row in rows.items())):
                with fits.open(BytesIO(body),memmap=False) as ff:
                    ff.verify("exception")
                    arrays[key]=(ff[0].data,ff[0].header)
            pixels,science=arrays["current"]
            archive_dq,mask=arrays["mask"]
            small,old=arrays["scienceCutout"]
            expected=f"ztf_{ref}_000282_zr_c08_o.fits"
            need(all(h["ORIGNAME"]==expected and h["FILTERID"]==2 for h in (science,mask,old))
                 and science["CCDID"]==8 and science["QID"]==1 and
                 all(abs(h["OBSJD"]-science["OBSJD"])<1e-8 for h in (mask,old)),"PRODUCT_IDENTITY")
            x,y,error=align(mask,science,pixels.shape,WCS,np)
            ox,oy,prior_error=align(mask,old,small.shape,WCS,np)
            startx,starty=ox-x,oy-y
            height,width=small.shape
            need(startx>=0 and starty>=0 and startx+width<=pixels.shape[1] and starty+height<=pixels.shape[0],
                 "PRIOR_CUTOUT_NOT_CONTAINED")
            need(np.array_equal(small,pixels[starty:starty+height,startx:startx+width],equal_nan=True),
                 "PRIOR_PIXELS_CHANGED")
            dq=archive_dq[y:y+pixels.shape[0],x:x+pixels.shape[1]]
            projection=WCS(science).celestial
            _,inside,ix,iy=positions(np,projection,sky,pixels.shape)
            clean=inside&(dq[iy,ix]==0)&np.isfinite(pixels[iy,ix])
            widths=[]
            rejected={}
            for star in cat:
                coord=SkyCoord(float(star["raMean"]),float(star["decMean"]),unit="deg")
                shape,reason=namespace["shape"](pixels,projection,coord,
                    lambda u,v:(dq[v,u].astype(np.uint16)&(65535^2050))==0)
                if reason:
                    rejected[reason]=rejected.get(reason,0)+1
                else:
                    widths.append(shape["momentGaussianEquivalentFwhmArcsec"])
            need(len(widths)>=40,"PSF_CONTROL_SUPPORT")
            path=f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/{date}/ztf_{ref}_000282_zr_c08_o_q1_sciimg.fits"
            url=path+f"?center=269.8416837542%2C-24.6847858830&size={size}arcsec&gzip=false"
            results[ref]=dict(asset=leaf,url=url,sha256=digest,bytes=len(raw),shape=list(pixels.shape),
                              maskSha256=rows["mask"]["sha256"],priorCutoutSha256=rows["scienceCutout"]["sha256"],
                              nativeOffset=[x,y],maxWcsErrorArcsec=max(error,prior_error),
                              exactPriorAreaPixels=int(small.size),stars=len(widths),rejections=rejected,
                              widthQuantiles=np.percentile(widths,[10,50,90]).tolist(),
                              all25InsideCells=int(inside.all(axis=1).sum()),
                              cleanAtLeast20of25Cells=int((clean.sum(axis=1)>=20).sum()))

    hook="        coverage={}"
    need(source.count(hook)==1,"GRID_INTERFACE")
    source=source.replace(hook,"        compare(np,tools,sky,positions)\n"+hook)
    scope=dict(__name__="m20_new_visits",compare=compare)
    exec(compile(source,str(root/GRID),"exec"),scope)
    scope["main"](root,work)
    need(len(results)==2,"VISIT_SCOPE")
    return dict(schema="BKL046_M20_ADDITIONAL_ZTF_CROP_VERIFICATION_V1",pins=PINS,
                field=282,ccd=8,quadrant=1,filter="r",results=results,
                commonDiffuseCoverageEvaluated=False,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(*(Path(item) for item in sys.argv[1:5]))
    with Path(sys.argv[5]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
