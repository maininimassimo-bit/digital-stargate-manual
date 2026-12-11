"""Qualify the existing ten wide 2019 ZTF archive visits on the frozen M20 grid."""
import ast
import csv
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys


SHAPE="BKL046-ZTF-M20-PS1-PSF-20261207/misura.py"
GRID="BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207/copertura.py"
CAT="BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207/ps1.csv"
ASTROMETRY="BKL046-ZTF-M20-PS1-Controllo-Astrometrico-20261207/riscontro.json"
BASE="BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207"
EXTRA="BKL046-ZTF-M20-Recupero-IRSA-Alternativo-20261207"
PINS={
    SHAPE:"3b8631cbc9c986ec55d6db4dcd4bb630a5f3c335f459ace806d43da28c7ccce6",
    GRID:"4a7f164a0f614ac9ff94d1f59df9f7e9df3d9b2bd3f764975b86ff1ebe1ae8cd",
    CAT:"f1c3587bc33f4c4614dde2f6bafeae09d9a9f1177eaed95d178c49966af645c8",
    ASTROMETRY:"e2445ee5900e8b7a49798226bd1b9458ebc6e52a1bd4e4ece6c52145914ae311",
}
MANIFESTS=(
    (BASE,"altre-visite","acquisizione-42arcmin.json","6144dddec0c94d7afa5cd8f33f4a3fb325cd09b8f673452ed051e07d1e6710d2"),
    (BASE,"altre-visite","recupero-42arcmin.json","e02df7fd1b6d50cf3b30662340c59288a82f55ea2ea8e4099807e5aad428848a"),
    (EXTRA,"visite","acquisizione-43-44arcmin.json","f5650d8dbb11fcf4180065584a77b772f7368d1d2112e2d01b9066593c4f745d"),
    (EXTRA,"visite-aggiunte","acquisizione-44-46arcmin.json","4d2f9abb2eed5f3d6daeb24acbd0f2b6c90f1fd2010fdea33cac11c451fd7e4a"),
    (EXTRA,"visite-finali","acquisizione-47-50arcmin.json","61896084a6d7d3f55c5963a8ac5a084b943f5ff5c186327ea54ace6d88871682"),
    (EXTRA,"ultima-visita","acquisizione-ultima.json","8f034d55687acce7325f893c914bf2bbde24fbf82d5c88cd1d32170a0f3ee960"),
)
FIRST=("20190620354757",{"sciimg":"ac8910bacebc907e4b1e32ac917a108d78ebb6455afd3d1f59907fb08675fa3b",
                        "mskimg":"eed79c4b8e0720e52494d59718f5dcc085c44db9a163b5efb2f17535235ebfba"})


def need(ok,message):
    if not ok:
        raise ValueError(message)


def pinned(path,want):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==want,"SOURCE:"+path.name)
    return raw


def roster(root):
    ref,first=FIRST
    assets={(ref,kind):(f"{BASE}/prima-visita-{kind}.fits.gz",digest) for kind,digest in first.items()}
    for package,sub,name,digest in MANIFESTS:
        for record in json.loads(pinned(root/package/name,digest)):
            if "file" not in record:
                continue
            r,k,leaf=record["ref"],record["kind"],record["file"]
            expected=f"ztf_{r}_000282_zr_c08_o_q1_{k}.fits"
            need(k in ("sciimg","mskimg") and leaf in (expected,expected+".gz") and (r,k) not in assets,
                 "PRODUCT_ROSTER")
            assets[r,k]=(f"{package}/{sub}/{leaf}",record["sha256"])
    refs=sorted({ref for ref,_ in assets})
    need(len(refs)==10 and all((r,k) in assets for r in refs for k in ("sciimg","mskimg")),"VISIT_SCOPE")
    return refs,assets


def aligned(root,assets,ref,np,fits,WCS):
    arrays={}
    for role in ("sciimg","mskimg"):
        file,digest=assets[ref,role]
        raw=pinned(root/file,digest)
        if raw.startswith(b"\x1f\x8b"):
            raw=gzip.decompress(raw)
        with fits.open(BytesIO(raw),memmap=False) as ff:
            ff.verify("exception")
            head=ff[0].header
            need(head["ORIGNAME"]==f"ztf_{ref}_000282_zr_c08_o.fits" and head["FILTER"]=="ZTF_r"
                 and head["FIELDID"]==282 and head["CCD_ID"]==8,"FITS_IDENTITY")
            arrays[role]=ff[0].data,head
    image,h=arrays["sciimg"]
    dq,m=arrays["mskimg"]
    need(h["QID"]==1 and h["EXPTIME"]==30. and abs(h["OBSJD"]-m["OBSJD"])<1e-8 and
         m["NAXIS"]==2 and dq.dtype.kind in "iu","MASK_IDENTITY")
    science,mask=WCS(h).celestial,WCS(m).celestial
    shift=mask.wcs.crpix-science.wcs.crpix
    delta=np.rint(shift).astype(int)
    need(np.max(np.abs(shift-delta))<=1e-8,"MASK_OFFSET")
    dx,dy=delta.tolist()
    x0,y0=max(0,-dx),max(0,-dy)
    x1,y1=min(image.shape[1],dq.shape[1]-dx),min(image.shape[0],dq.shape[0]-dy)
    need(x1>x0 and y1>y0,"EMPTY_INTERSECTION")
    xs,ys=np.meshgrid(np.linspace(x0,x1-1,5),np.linspace(y0,y1-1,5))
    deviation=mask.pixel_to_world(xs+dx,ys+dy).separation(science.pixel_to_world(xs,ys)).arcsec
    need(np.isfinite(deviation).all() and deviation.max()<=0.001,"MASK_WCS")
    region=science.slice((slice(y0,y1),slice(x0,x1)))
    return (image[y0:y1,x0:x1],dq[y0+dy:y1+dy,x0+dx:x1+dx],region,h,
            dict(scienceOrigin=[x0,y0],maskOffset=[dx,dy],maxAlignmentArcsec=float(deviation.max())))


def main(root,work):
    refs,assets=roster(root)
    source=pinned(root/GRID,PINS[GRID]).decode("utf-8-sig")
    astrometry=json.loads(pinned(root/ASTROMETRY,PINS[ASTROMETRY]))
    ids={row["id"] for row in astrometry["result"]["stars"]}
    cat=[r for r in csv.DictReader(StringIO(pinned(root/CAT,PINS[CAT]).decode("utf-8-sig"))) if r["objID"] in ids]
    need(len(cat)==len(ids)==111,"STAR_HANDOFF")
    tree=ast.parse(pinned(root/SHAPE,PINS[SHAPE]))
    parts=[body for body in ast.walk(tree) if isinstance(body,ast.FunctionDef)
           and body.name in ("aperture_fraction","shape")]
    need(len(parts)==2,"PSF_INTERFACE")
    decoded=compile(ast.Module(body=parts,type_ignores=[]),str(root/SHAPE),"exec")
    results={}

    def compare(np,tools,sky,positions):
        from astropy.coordinates import SkyCoord
        from astropy.wcs.utils import proj_plane_pixel_scales
        namespace=dict(np=np,proj_plane_pixel_scales=proj_plane_pixel_scales,need=need)
        exec(decoded,namespace)
        for ref in refs:
            image,dq,projection,head,geometry=aligned(root,assets,ref,np,tools["fits"],tools["WCS"])
            _,inside,ix,iy=positions(np,projection,sky,image.shape)
            clean=inside&(dq[iy,ix]==0)&np.isfinite(image[iy,ix])
            widths=[]
            rejected={}
            for star in cat:
                coord=SkyCoord(float(star["raMean"]),float(star["decMean"]),unit="deg")
                shape,reason=namespace["shape"](image,projection,coord,
                    lambda u,v:(dq[v,u].astype(np.uint16)&(65535^2050))==0)
                if reason:
                    rejected[reason]=rejected.get(reason,0)+1
                else:
                    widths.append(shape["momentGaussianEquivalentFwhmArcsec"])
            quantile=np.percentile(widths,[10,50,90]).tolist() if widths else None
            eligible=len(widths)>=40 and quantile[1]<4.
            results[ref]=dict(products={k:assets[ref,k] for k in ("sciimg","mskimg")},geometry=geometry,
                              psfStars=len(widths),rejections=rejected,widthQuantilesArcsec=quantile,
                              all25InsideCells=int(inside.all(axis=1).sum()),
                              cleanAtLeast20of25Cells=int((clean.sum(axis=1)>=20).sum()),eligible4arcsec=bool(eligible),
                              zeroPoint=float(head["MAGZP"]),nativeWcsReferenceDeg=projection.wcs.crval.tolist())

    hook="        coverage={}"
    need(source.count(hook)==1,"GRID_INTERFACE")
    source=source.replace(hook,"        compare(np,tools,sky,positions)\n"+hook)
    scope=dict(__name__="m20_archived_2019",compare=compare)
    exec(compile(source,str(root/GRID),"exec"),scope)
    scope["main"](root,work)
    need(len(results)==10,"VISIT_REPLAY")
    return dict(schema="BKL046_M20_ARCHIVED_2019_WIDE_QUALIFICATION_V1",
                pins=PINS,manifestPins={package+"/"+name:digest for package,_,name,digest in MANIFESTS},
                results=results,photoscientificQualification=False,commonCoverageAfterConvolutionRun=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
