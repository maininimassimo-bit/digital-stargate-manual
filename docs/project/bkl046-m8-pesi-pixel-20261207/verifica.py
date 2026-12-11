"""Read M8 VPHAS science and confidence together at the frozen sky samples."""

from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET


BASE="BKL046-M8-Trisurvey-Copertura-20261207"
DRIVER="copertura.py"
REPORT="riscontro.json"
SELECTION="eso-ritagli.json"
PINS={
    DRIVER: "bdb2c5e9c26578c281204a6aec08bab030ca1fc85db27a7fc25e5d801ad9e418",
    SELECTION: "58e570f13c7dff6275256c353feddf802dea777938c0f38ecd4516e3db141153",
    REPORT:"2c97d8e000a44b3166771bf4e91f9630eed2985751e789aac73b4d916184dab1",
}
ROLES={"ha":"NB_659","r":"r_SDSS","i":"i_SDSS"}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def read(path, digest):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==digest,str(path))
    return raw


def verify_bands(np, sky, base, manifest, selected, assets):
    from astropy.io import fits
    from astropy.wcs import WCS

    def bounds(wcs, sky, shape):
        x,y=wcs.world_to_pixel(sky)
        finite=np.isfinite(x)&np.isfinite(y)
        ix=np.rint(np.where(finite,x,0)).astype(int)
        iy=np.rint(np.where(finite,y,0)).astype(int)
        inside=finite&(ix>=0)&(ix<shape[1])&(iy>=0)&(iy<shape[0])
        return inside,ix,iy

    def check_cutout(ext, cut):
        y,x=np.meshgrid(np.linspace(0,cut.shape[0]-1,5),np.linspace(0,cut.shape[1]-1,5),indexing="ij")
        origin=WCS(cut.header).celestial
        dest=WCS(ext.header).celestial
        u,v=dest.world_to_pixel(origin.pixel_to_world(x,y))
        dx,dy=[round(float(t)) for t in (u[0,0],v[0,0])]
        maxerr=float(max(np.max(np.abs(u-x-dx)),np.max(np.abs(v-y-dy))))
        need(maxerr<1e-4 and dx>=0 and dy>=0 and dx+cut.shape[1]<=ext.shape[1]
             and dy+cut.shape[0]<=ext.shape[0],"NON_INTEGRAL_SODA_OFFSET")
        raw=ext.section[dy:dy+cut.shape[0],dx:dx+cut.shape[1]]
        equal=np.equal(raw,cut.data)|(np.isnan(raw)&np.isnan(cut.data))
        need(equal.all(),"SODA_FULL_PIXELS_DIFFER")
        return dict(allPixels=int(equal.size),nativeOffset=[dx,dy],maxPixelError=maxerr)

    all_bands={}
    for role, band in ROLES.items():
        spec=selected["samples"][band]
        xml=base/f"datalink-{role}.xml"
        need(sha(xml)==spec["datalinkSha256"],"DATALINK_PIN")
        table=[[c.text for c in row.findall("{*}TD")] for row in ET.parse(xml).findall(".//{*}TR")]
        for suffix, semantic,key in (("sci","#this","product"),("conf","#auxiliary","weightProduct")):
            matches=[x for x in table if x[4]==semantic and (x[1] or "").endswith("/"+spec[key])]
            item=manifest[f"{role}-{suffix}.fz"]
            need(len(matches)==1 and matches[0][1]==item["url"] and int(matches[0][7])==item["bytes"],"DATALINK_PRODUCT")
        paths=[assets/f"{role}-{tag}.fz" for tag in ("sci","conf")]
        need(sha(base/f"sample-{role}.fits")==spec["sha256"],"CENTRAL_CUTOUT_PIN")
        with fits.open(paths[0]) as science, fits.open(paths[1]) as weights, fits.open(base/f"sample-{role}.fits") as cut:
            science.verify("exception")
            weights.verify("exception")
            need(science[0].header["FILTER"]==band and science[0].header["DATE-OBS"]==spec["obsDate"],"SCIENCE_IDENTITY")
            need(len(science)==len(weights)==33 and set(h.name for h in science)==set(h.name for h in weights),
                 "CCD_EXTENSION_ROSTER")
            central=check_cutout(science[spec["ccd"]],cut[spec["ccd"]])
            found=np.zeros(sky.shape,dtype=bool)
            flux=np.full(sky.shape,np.nan)
            quality=np.full(sky.shape,-1,dtype=np.int16)
            chips=np.full(sky.shape,-1,dtype=np.int16)
            used={}
            for ext in science[1:]:
                inside,ix,iy=bounds(WCS(ext.header).celestial,sky,ext.shape)
                if not inside.any():
                    continue
                need(not (found&inside).any(),"AMBIGUOUS_CCD")
                conf=weights[ext.name]
                need(conf.shape==ext.shape and ext.shape==(4100,2048),"WEIGHT_IMAGE_SHAPE")
                uu,vv=ix[inside],iy[inside]
                x0,y0=int(uu.min()),int(vv.min())
                x1,y1=int(uu.max())+1,int(vv.max())+1
                patch=ext.section[y0:y1,x0:x1]
                weight=conf.section[y0:y1,x0:x1]
                need(weight.dtype.kind in "iu","WEIGHT_IMAGE_TYPE")
                current=weight[vv-y0,uu-x0]
                flux[inside]=patch[vv-y0,uu-x0]
                quality[inside]=current
                chips[inside]=int(ext.name.rsplit("#",1)[1])
                found|=inside
                used[ext.name]=dict(samples=int(inside.sum()),finite=int(np.isfinite(flux[inside]).sum()),
                    confidenceMin=int(current.min()),confidenceMax=int(current.max()))
            need(found.any(),"EMPTY_M8_BAND")
            all_bands[band]=dict(flux=flux,quality=quality,chips=chips,detectors=used,central=central)
    return all_bands


def main(root, work, assets, target):
    base=root/BASE
    manifest=json.loads((work/"ingressi.json").read_bytes())
    for name,item in manifest.items():
        path=assets/name
        need(path.stat().st_size==item["bytes"] and sha(path)==item["sha256"],str(path))
    selected=json.loads(read(base/SELECTION,PINS[SELECTION]))
    expected=json.loads(read(base/REPORT,PINS[REPORT]))
    source=read(base/DRIVER,PINS[DRIVER]).decode("utf8")
    reports={}
    table={}

    def inject(np, sky, grids, repeated, two):
        products=verify_bands(np,sky,base,manifest,selected,assets)
        fine=np.logical_and.reduce([np.isfinite(item["flux"]) for item in products.values()])
        def count(support):
            cells=np.flatnonzero(support.sum(axis=1)>=20)
            return dict(cells=len(cells),samples=int(support[cells].sum()),
                        shassa={field:len({slots[i] for i in cells if i in slots}) for field,slots in grids.items()})
        for limit in (1,50,90,100):
            usable=fine&np.logical_and.reduce([item["quality"]>=limit for item in products.values()])
            reports[str(limit)]=dict(vphas=count(usable),
                oneGeometricZtfNightPerYear=count(usable&two),twoGeometricZtfNightsPerYear=count(usable&repeated))
        for band,item in products.items():
            bucket=band.split("_")[0] if band!="NB_659" else "ha"
            for name in ("flux","quality","chips"):
                table[bucket+"_"+name]=item[name]
        table.update(ra=sky.ra.deg,dec=sky.dec.deg)
        reports["detectors"]={band:item["detectors"] for band,item in products.items()}
        reports["centralScienceExact"]={band:item["central"] for band,item in products.items()}
        with target.open("xb") as stream:
            np.savez_compressed(stream,**table)

    hook="    candidates=[]"
    need(source.count(hook)==1,"M8_GEOMETRY_INTERFACE")
    scope=dict(__name__="m8_paired_confidence",inject=inject)
    exec(compile(source.replace(hook,"    inject(np,sky,grids,repeated,two)\n"+hook),str(base/DRIVER),"exec"),scope)
    parent=scope["science"](root,base)
    need(parent==expected,"ORIGINAL_GEOMETRY_REPLAY")
    return dict(schema="BKL046_M8_VPHAS_MATCHED_PIXELS_V1",pins=PINS,
                productPins=manifest,result=reports,sampleArraySha256=sha(target),
                confidenceUsedAsQualityNotVariance=True, ztfQualityVerified=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(*(Path(arg) for arg in sys.argv[1:5]))
    with Path(sys.argv[5]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")