"""Measure masked 4 arcsec coverage on the frozen 2018 and 2019 epochs."""
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys


DRIVER="BKL046-M20-Copertura-Otto-Visite-20261207/verifica.py"
BASE="BKL046-M20-Copertura-Otto-Visite-20261207/riscontro.json"
SIX="BKL046-M20-Copertura-Sei-Visite-20261207/verifica.py"
QUALIFY="BKL046-M20-Visite-Archiviate-2019-20261207/verifica.py"
REPORT="BKL046-M20-Visite-Archiviate-2019-20261207/riscontro.json"
SHASSA="BKL046-M8-M20-SHASSA-riferimento-v1/153.sm.fits.gz"
PINS={
    DRIVER:"182b07de2099ebb36850bc6f4feab3f7412460ea039c3e66c9ae3c4cbaad57db",
    BASE:"f5ab57522cacb5b9a8604709eba2634e3bd0a3af076df26c1fefc61267c917c5",
    SIX:"a3b52c9444632153316357128fdeee10e6cc88bd683939432ea90f5b2e192e9d",
    QUALIFY:"432b96e7d002421a610a28e451315ba99159245b041361bc916cbde60462f447",
    REPORT:"c8b0a5a898dda8295c2fea5776bcb764e83d78a5ed918efe80dd9f5cff1b0a68",
    SHASSA:"8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f",
}


def pinned(root,file):
    raw=(root/file).read_bytes()
    if sha256(raw).hexdigest()!=PINS[file]:
        raise ValueError("SOURCE:"+file)
    return raw


def broaden(root,work,assets,science,masks,june):
    source=pinned(root,DRIVER).decode("utf-8-sig")
    previous=json.loads(pinned(root,BASE))
    pinned(root,SIX)
    helper=runpy.run_path(str(root/SIX))
    pinned(root,QUALIFY)
    wide=runpy.run_path(str(root/QUALIFY))
    refs,files=wide["roster"](root)
    qualification=json.loads(pinned(root,REPORT))["results"]
    if refs!=list(qualification) or not all(qualification[ref]["eligible4arcsec"] for ref in refs):
        raise ValueError("2019_QUALIFIED_ROSTER")
    reference=pinned(root,SHASSA)
    diagnostics=[]
    sample=helper["sampler"](root,diagnostics)
    output={}

    def collect(np,tools,visits,sky,common,xs,ys,targets,bands):
        from astropy.wcs.utils import proj_plane_pixel_scales
        fits,WCS=tools["fits"],tools["WCS"]
        old=np.isfinite(np.stack(targets)).sum(axis=0)
        new=np.zeros(old.shape,dtype=int)
        independent={}
        for ref in refs:
            image,dq,projection,header,geometry=wide["aligned"](root,files,ref,np,fits,WCS)
            qualified=qualification[ref]
            if geometry!=qualified["geometry"] or any(
                list(files[ref,k])!=qualified["products"][k] for k in ("sciimg","mskimg")
            ):
                raise ValueError("2019_VISIT_GEOMETRY")
            scale=float(np.sqrt(np.prod(proj_plane_pixel_scales(projection))))*3600
            x,y=projection.world_to_pixel(sky)
            finite=np.isfinite(x)&np.isfinite(y)
            u=np.rint(np.where(finite,x,0)).astype(int)
            v=np.rint(np.where(finite,y,0)).astype(int)
            inside=finite&(u>=0)&(u<image.shape[1])&(v>=0)&(v<image.shape[0])
            sigma=qualified["widthQuantilesArcsec"][1]/2.3548200450309493/scale
            values=sample(np,image,dq,u,v,inside,scale,sigma)
            good=np.isfinite(values)
            new+=good
            independent[ref]=good
        support=common & np.all(np.isfinite(np.stack(bands)),axis=0)
        original=common.sum(axis=1)>=20
        groups=(xs>=np.median(xs[original])).astype(int)+2*(ys>=np.median(ys[original])).astype(int)
        with fits.open(BytesIO(gzip.decompress(reference))) as ff:
            ref=ff[0].data
            header=ff[0].header
            if header["BUNIT"]!="dR":
                raise ValueError("SHASSA_UNIT")
            xx,yy=WCS(header,fix=False).celestial.world_to_pixel(sky[:,12])
            slots={}
            for i,(a,b) in enumerate(zip(xx,yy,strict=True)):
                if np.isfinite([a,b]).all():
                    u,v=round(a),round(b)
                    if 0<=u<ref.shape[1] and 0<=v<ref.shape[0] and np.isfinite(ref[v,u]):
                        slots[i]=(u,v)

        def describe(mask):
            current=support&mask
            cells=current.sum(axis=1)>=20
            keys={slots[i] for i in np.flatnonzero(cells) if i in slots}
            return dict(cells=int(cells.sum()),shassaPixels=len(keys),samples=int(current[cells].sum()),
                        fineCellsByQuadrant=[int((cells&(groups==g)).sum()) for g in range(4)])

        output.update(byYear={"2018":{str(k):describe(old>=k) for k in (1,2,3,4)},
                              "2019":{str(k):describe(new>=k) for k in (1,2,3,4)}},
                      combined={str(k):describe(old+new>=k) for k in (1,2,3,4)},
                      crossYear=describe((old>=1)&(new>=1)),
                      crossYearWithTwoPerEpoch=describe((old>=2)&(new>=2)),
                      addOneVisit={ref:describe(old+good>=2) for ref,good in independent.items()},
                      originalVisitIds=[visit[0] for visit in visits])
    hook="        output.update(extended_callback(np,tools,result_visits,sky,common,xs,ys,result_masks,bands))"
    if source.count(hook)!=1:
        raise ValueError("EIGHT_VISIT_INTERFACE")
    source=source.replace(hook,hook+"\n        collect_epoch(np,tools,result_visits,sky,common,xs,ys,result_masks,bands)")
    scope=dict(__name__="m20_epochs",collect_epoch=collect)
    exec(compile(source,str(root/DRIVER),"exec"),scope)
    actual=scope["main"](root,work,assets,science,masks,june)
    if actual!=previous or any(output["byYear"]["2018"][str(k)]!=previous["result"]["sampleWise"][str(k)] for k in (1,2,3,4)):
        raise ValueError("EIGHT_VISIT_REPLAY")
    return dict(schema="BKL046_M20_4ARCSEC_CROSS_EPOCH_COVERAGE_V1",pins=PINS,
                addedVisits=refs,requiredShassaPixels=250,minSamplesPerCell=20,
                newVisitQuality=dict(zip(refs,diagnostics,strict=True)),result=output,
                commonPhotometryRun=False,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=broaden(*(Path(item) for item in sys.argv[1:7]))
    with Path(sys.argv[7]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
