"""Separate continuum-proxy sensitivity from independent PS1 i coverage."""
import ast
from contextlib import ExitStack
import csv
from hashlib import file_digest,sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys


DRIVER="BKL046-M20-ZTF-VPHAS-Confronto-Diffuso-20261207/confronta.py"
BASE="BKL046-M20-ZTF-VPHAS-Confronto-Diffuso-20261207/riscontro.json"
SHAPE="BKL046-ZTF-M20-PS1-PSF-20261207/misura.py"
CAT="BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207/ps1.csv"
ASTROMETRY="BKL046-ZTF-M20-PS1-Controllo-Astrometrico-20261207/riscontro.json"
SIX="BKL046-M20-Copertura-Sei-Visite-20261207/verifica.py"
PS1="BKL046-ZTF-M20-PS1-Continuo-i-20261207"
PINS={
    DRIVER:"97624863616ff82c8d1a677d89b4988751eeddee766306635b86dad6520b7a05",
    BASE:"2cacc099c2166ff09e66f4514824aee4726dfc3d01a732ce28c20cee5f9a1475",
    SHAPE:"3b8631cbc9c986ec55d6db4dcd4bb630a5f3c335f459ace806d43da28c7ccce6",
    CAT:"f1c3587bc33f4c4614dde2f6bafeae09d9a9f1177eaed95d178c49966af645c8",
    ASTROMETRY:"e2445ee5900e8b7a49798226bd1b9458ebc6e52a1bd4e4ece6c52145914ae311",
    SIX:"a3b52c9444632153316357128fdeee10e6cc88bd683939432ea90f5b2e192e9d",
    PS1+"/stack.fits":"96670a4eaeecf371805c132dc6e4f25bd8a043c3019fdf08ff6402fc80b05e5e",
    PS1+"/stack.wt.fits":"239a0d74e0c34e7cacd2a921cccf98df0469ad89477d9e3d483afdcda04e1f95",
    PS1+"/mask-original.fits":"fb781207362ced38c82609b1e7b281c5bb76b87c428ac6b9b40944dd36bb5605",
}
MIN=250


def need(condition,message):
    if not condition:
        raise ValueError(message)


def path(root,file):
    name=root/file
    with name.open("rb") as stream:
        actual=file_digest(stream,"sha256").hexdigest()
    need(actual==PINS[file],"SOURCE:"+file)
    return name


def patch(source,old,new):
    need(source.count(old)==1,"INTERFACE:"+old)
    return source.replace(old,new)


def control_ps1(root,np,tools,sky,science_support,sample):
    from astropy.coordinates import SkyCoord
    from astropy.wcs.utils import proj_plane_pixel_scales
    fits,WCS=tools["fits"],tools["WCS"]
    with ExitStack() as stack:
        frames={name:stack.enter_context(fits.open(path(root,PS1+"/"+name),memmap=False))
                for name in ("stack.fits","stack.wt.fits","mask-original.fits")}
        science,weight=frames["stack.fits"][0],frames["stack.wt.fits"][0]
        masks=[h for h in frames["mask-original.fits"] if h.data is not None and h.header.get("NAXIS")==2]
        need(science.shape==weight.shape==(4600,4600) and len(masks)==1,"PS1_SHAPE")
        mask=masks[0]
        need(mask.data.dtype.kind=="u" and mask.data.dtype.itemsize==2,"PS1_MASK_DTYPE")
        projection=WCS(science.header).celestial
        px,py=projection.world_to_pixel(sky)
        inside=np.isfinite(px)&np.isfinite(py)&(px>=0)&(py>=0)&(px<science.shape[1])&(py<science.shape[0])
        x=np.rint(np.where(inside,px,0)).astype(int)
        y=np.rint(np.where(inside,py,0)).astype(int)
        inside &= (x<science.shape[1])&(y<science.shape[0])
        chosen=inside&science_support
        need(chosen.any(),"PS1_FOOTPRINT")
        anchor_x,anchor_y=x[chosen],y[chosen]
        mx,my=np.meshgrid(np.linspace(anchor_x.min(),anchor_x.max(),9),np.linspace(anchor_y.min(),anchor_y.max(),9))
        control=projection.pixel_to_world(mx,my)
        shifts={}
        for label,hdu in (("mask",mask),("weight",weight)):
            w=WCS(hdu.header).celestial
            u,v=w.world_to_pixel(control)
            dx,dy=np.rint([np.median(u-mx),np.median(v-my)]).astype(int)
            integer=np.max(np.abs(u-mx-dx))<1e-3 and np.max(np.abs(v-my-dy))<1e-3
            if label=="weight":
                need(integer,"PS1_WEIGHT_WCS")
            shifts[label]=(int(dx),int(dy)) if integer else None

        def indices(label,u,v):
            if shifts[label] is not None:
                dx,dy=shifts[label]
                a,b=u+dx,v+dy
                return a,b,np.ones(u.shape,dtype=bool)
            projection_mask=WCS(mask.header).celestial
            a=np.empty(u.size,dtype=np.int32)
            b=np.empty_like(a)
            finite=np.zeros(u.size,dtype=bool)
            flat_u,flat_v=u.ravel(),v.ravel()
            for start in range(0,u.size,200000):
                chunk=slice(start,start+200000)
                xx,yy=projection_mask.world_to_pixel(projection.pixel_to_world(flat_u[chunk],flat_v[chunk]))
                good=np.isfinite(xx)&np.isfinite(yy)
                a[chunk]=np.rint(np.where(good,xx,0)).astype(np.int32)
                b[chunk]=np.rint(np.where(good,yy,0)).astype(np.int32)
                finite[chunk]=good
            return a.reshape(u.shape),b.reshape(u.shape),finite.reshape(u.shape)

        def valid(u,v):
            flag=np.ones(u.shape,dtype=bool)
            for label,hdu in (("mask",mask),("weight",weight)):
                a,b,finite=indices(label,u,v)
                at=finite&(a>=0)&(b>=0)&(a<hdu.shape[1])&(b<hdu.shape[0])
                value=hdu.data[np.clip(b,0,hdu.shape[0]-1),np.clip(a,0,hdu.shape[1]-1)]
                flag &= at & ((value==0) if label=="mask" else (np.isfinite(value)&(value>0)))
            return flag

        tree=ast.parse(path(root,SHAPE).read_bytes())
        parts=[body for body in ast.walk(tree) if isinstance(body,ast.FunctionDef)
               and body.name in ("aperture_fraction","shape")]
        need(len(parts)==2,"PSF_INTERFACE")
        ns=dict(np=np,proj_plane_pixel_scales=proj_plane_pixel_scales,need=need)
        exec(compile(ast.Module(body=parts,type_ignores=[]),str(root/SHAPE),"exec"),ns)
        ids={row["id"] for row in json.loads(path(root,ASTROMETRY).read_bytes())["result"]["stars"]}
        cat=[r for r in csv.DictReader(StringIO(path(root,CAT).read_text(encoding="utf-8-sig"))) if r["objID"] in ids]
        need(len(cat)==len(ids)==111,"STAR_HANDOFF")
        widths=[]
        for row in cat:
            coordinate=SkyCoord(float(row["raMean"]),float(row["decMean"]),unit="deg")
            measured,reason=ns["shape"](science.data,projection,coordinate,valid)
            if reason is None:
                widths.append(measured["momentGaussianEquivalentFwhmArcsec"])
        need(len(widths)>=40 and np.median(widths)<4,"PS1_I_PSF")
        scale=float(np.sqrt(np.prod(proj_plane_pixel_scales(projection))))*3600
        sigma=float(np.median(widths))/2.3548200450309493/scale
        pad=int(np.ceil(4*(4/2.3548200450309493/scale)))+4
        x0,y0=max(0,int(anchor_x.min())-pad),max(0,int(anchor_y.min())-pad)
        x1,y1=min(science.shape[1],int(anchor_x.max())+pad+1),min(science.shape[0],int(anchor_y.max())+pad+1)
        ix,iy=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1))
        valid_mask=(~valid(ix,iy)).astype(np.uint8)
        native=valid(x,y)&inside
        broadened=sample(np,science.data[y0:y1,x0:x1],valid_mask,x-x0,y-y0,chosen,scale,sigma)
        return broadened,dict(nativeValidOnOriginalSupport=int((native&science_support).sum()),
                              psfStars=len(widths),medianFwhmArcsec=float(np.median(widths)),shifts=shifts)


def main(root,work,assets,archive):
    source=path(root,DRIVER).read_text(encoding="utf-8-sig")
    previous=json.loads(path(root,BASE).read_bytes())
    diagnostics=[]
    sample=runpy.run_path(str(path(root,SIX)))["sampler"](root,diagnostics)
    output={}

    def compare(np,tools,sky,x,y,cells,coarse,shassa,bands,flux,grey,usable,ids,evaluate):
        output["vphasI"]=evaluate(np,x,y,cells,coarse,shassa,bands,flux,grey,usable,ids,
                                    configs={"planeAndI":(2,)})
        values,stats=control_ps1(root,np,tools,sky,usable,sample)
        common=usable&np.isfinite(values)
        qualified=common[cells].sum(axis=1)>=20
        good_slots,inverse=np.unique(coarse[qualified],return_inverse=True)
        kept=cells[qualified]
        u=np.zeros_like(usable)
        u[kept]=common[kept]
        output["ps1ISupport"]=dict(psf=stats,shassaPixels=len(good_slots),cells=len(kept),samples=int(u.sum()),
                                   maskRule=diagnostics[-1],status="MEASURED" if len(good_slots)>=MIN else "INSUFFICIENT_SUPPORT")
        if len(good_slots)>=MIN:
            output["matchedProxyControl"]=evaluate(np,x,y,kept,inverse,shassa[good_slots],(*bands,values),
                flux,grey,u,ids,configs={"plane":(),"planeAndR":(1,),"planeAndVphasI":(2,),
                                         "planeAndPs1I":(3,),"planeAndRPs1I":(1,3)})

    source=patch(source,"def evaluate(np,x,y,cells,coarse,shassa,bands,flux,grey,usable,ids):",
                 "def evaluate(np,x,y,cells,coarse,shassa,bands,flux,grey,usable,ids,configs=None):")
    source=patch(source,'    configs={"plane":(),"planeAndR":(1,),"planeAndRI":(1,2)}',
                 '    if configs is None:\n        configs={"plane":(),"planeAndR":(1,),"planeAndRI":(1,2)}')
    hook="            metrics=evaluate(np,xs,ys,kept,slot,shassa,bands,flux,grey,usable,ids)"
    source=patch(source,hook,hook+"\n            compare_proxy(np,tools,sky,xs,ys,kept,slot,shassa,bands,flux,grey,usable,ids,evaluate)")
    scope=dict(__name__="m20_proxy",compare_proxy=compare)
    exec(compile(source,str(root/DRIVER),"exec"),scope)
    actual=scope["main"](root,work,assets,archive)
    need(actual==previous and len(output)>0,"DIFFUSE_REPLAY")
    return dict(schema="BKL046_M20_CONTINUUM_PROXY_SENSITIVITY_4ARCSEC_V1",pins=PINS,
                minimumShassaPixels=MIN,previousSupport=252,result=output,
                closesContinuumCalibration=False,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(*(Path(item) for item in sys.argv[1:5]))
    with Path(sys.argv[5]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
