"""Verify the eight-visit ZTF coverage candidate with the fixed 4 arcsec protocol."""
import ast
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import runpy
import sys


SIX="BKL046-M20-Copertura-Sei-Visite-20261207/verifica.py"
BASE="BKL046-M20-Copertura-Sei-Visite-20261207/riscontro.json"
JUNE04="BKL046-M20-Mappa-Deficit-ZTF-20261207/candidata.json"
JUNE14="BKL046-M20-Copertura-Otto-Visite-20261207/candidata-14-giugno.json"
SHAPE="BKL046-ZTF-M20-PS1-PSF-20261207/misura.py"
ALIGN="BKL046-ZTF-Flat-Substitution-20261207/misura.py"
GRID="BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207/copertura.py"
CAT="BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207/ps1.csv"
ASTROMETRY="BKL046-ZTF-M20-PS1-Controllo-Astrometrico-20261207/riscontro.json"
PINS={
    SIX:"a3b52c9444632153316357128fdeee10e6cc88bd683939432ea90f5b2e192e9d",
    BASE:"17b330ac594b11d5b06dead166e888caa1954b899970471c8aedc77854dc43b5",
    JUNE04:"4efa57a59e6e46b0b06fcc0d2bf80315cf4a167c3f82daa96f7492493d65a100",
    JUNE14:"0659a06b63b206a60e91fce8b2663398157ecb69429b8744bf65949f8c2346fe",
    SHAPE:"3b8631cbc9c986ec55d6db4dcd4bb630a5f3c335f459ace806d43da28c7ccce6",
    ALIGN:"596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca",
    GRID:"4a7f164a0f614ac9ff94d1f59df9f7e9df3d9b2bd3f764975b86ff1ebe1ae8cd",
    CAT:"f1c3587bc33f4c4614dde2f6bafeae09d9a9f1177eaed95d178c49966af645c8",
    ASTROMETRY:"e2445ee5900e8b7a49798226bd1b9458ebc6e52a1bd4e4ece6c52145914ae311",
}


def need(condition,message):
    if not condition:
        raise ValueError(message)


def pinned(path,want):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==want,"SOURCE:"+path.name)
    return raw


def patch(source,old,new):
    need(source.count(old)==1,"INTERFACE:"+old)
    return source.replace(old,new)


def main(root,work,assets,science,mask_folder,june):
    source=pinned(root/SIX,PINS[SIX]).decode("utf-8-sig")
    previous=json.loads(pinned(root/BASE,PINS[BASE]))
    candidates=[json.loads(pinned(root/key,PINS[key])) for key in (JUNE04,JUNE14)]
    ids={row["id"] for row in json.loads(pinned(root/ASTROMETRY,PINS[ASTROMETRY]))["result"]["stars"]}
    cat=[r for r in csv.DictReader(StringIO(pinned(root/CAT,PINS[CAT]).decode("utf-8-sig"))) if r["objID"] in ids]
    need(len(cat)==len(ids)==111,"STAR_HANDOFF")
    tree=ast.parse(pinned(root/SHAPE,PINS[SHAPE]))
    parts=[body for body in ast.walk(tree) if isinstance(body,ast.FunctionDef)
           and body.name in ("aperture_fraction","shape")]
    need(len(parts)==2,"PSF_INTERFACE")
    decoded=compile(ast.Module(body=parts,type_ignores=[]),str(root/SHAPE),"exec")
    pinned(root/ALIGN,PINS[ALIGN])
    align=runpy.run_path(str(root/ALIGN))["offset_from_wcs"]
    pinned(root/GRID,PINS[GRID])
    positions=runpy.run_path(str(root/GRID))["positions"]
    output={}
    diagnostics=[]
    measured={}

    def collect(np,tools,visits,sky,common,xs,ys,targets,bands,extended_callback):
        from astropy.coordinates import SkyCoord
        from astropy.wcs.utils import proj_plane_pixel_scales
        namespace=dict(np=np,proj_plane_pixel_scales=proj_plane_pixel_scales,need=need)
        exec(decoded,namespace)
        result_visits=list(visits)
        result_masks=list(targets)
        fits,WCS=tools["fits"],tools["WCS"]
        for candidate in candidates:
            ref=candidate["ref"]
            products={}
            for role,item in candidate["products"].items():
                with fits.open(BytesIO(pinned(june/item["name"],item["sha256"])),memmap=False) as ff:
                    ff.verify("exception")
                    products[role]=(ff[0].data,ff[0].header)
            pixels,science_header=products["science"]
            mask,mask_header=products["mask"]
            x0,y0,err=align(mask_header,science_header,pixels.shape,WCS,np)
            need([x0,y0]==candidate["nativeOffset"] and err<=0.001,"CANDIDATE_WCS")
            dq=mask[y0:y0+pixels.shape[0],x0:x0+pixels.shape[1]]
            projection=WCS(science_header).celestial
            widths=[]
            rejected={}
            for star in cat:
                skypos=SkyCoord(float(star["raMean"]),float(star["decMean"]),unit="deg")
                shape,reason=namespace["shape"](pixels,projection,skypos,
                    lambda u,v:(dq[v,u].astype(np.uint16)&(65535^2050))==0)
                if reason:
                    rejected[reason]=rejected.get(reason,0)+1
                else:
                    widths.append(shape["momentGaussianEquivalentFwhmArcsec"])
            need(len(widths)>=40,"PSF_SUPPORT:"+ref)
            quantiles=np.percentile(widths,[10,50,90]).tolist()
            need(quantiles[1]<4.,"DECONVOLUTION_NOT_ALLOWED")
            scale=float(np.sqrt(np.prod(proj_plane_pixel_scales(projection))))*3600
            _,inside,u,v=positions(np,projection,sky,pixels.shape)
            flux=sample(np,pixels,dq,u,v,inside,scale,quantiles[1]/2.3548200450309493/scale)
            result_visits.append((ref,None,None,None))
            result_masks.append(flux)
            measured[ref]=dict(stars=len(widths),psfEquivalentFwhmQuantilesArcsec=quantiles,
                               rejections=rejected,mask=diagnostics[-1])
        output.update(extended_callback(np,tools,result_visits,sky,common,xs,ys,result_masks,bands))

    source=patch(source,'"if len(visits)!=(6 if extend else 4) or len(bands)!=3:"',
        '"if (len(visits) not in (6,8) if extend else len(visits)!=4) or len(bands)!=3:"')
    hook="            output.update(extended_callback(np,tools,nvisits,sky,common,xs,ys,targets,bands))"
    source=patch(source,hook,hook+"\n            collect(np,tools,nvisits,sky,common,xs,ys,targets,bands,extended_callback)")
    scope=dict(__name__="m20_eight",collect=collect)
    exec(compile(source,str(root/SIX),"exec"),scope)
    sample=scope["sampler"](root,diagnostics)
    old=scope["broaden"](root,work,assets,science,mask_folder)
    need(old==previous,"SIX_VISIT_REPLAY")
    need(output["vphasCommon"]==previous["result"]["vphasCommon"] and len(measured)==2,"FIXED_REFERENCE_SUPPORT")
    gains={}
    for mode in ("sampleWise","sameVisitsInCell"):
        gains[mode]={}
        for k in ("1","2","3","4","5","6"):
            original=previous["result"][mode][k]
            current=output[mode][k]
            gain={key:current[key]-original[key] for key in ("cells","shassaPixels")}
            need(min(gain.values())>=0,"SUPPORT_DECREASE")
            gains[mode][k]=gain
    return dict(schema="BKL046_M20_4ARCSEC_EIGHT_VISIT_COVERAGE_V1",pins=PINS,
                requiredShassaPixels=250,minSamplesPerCell=20,addedVisits=measured,result=output,
                gains=gains,commonPhotometryRun=False,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(*(Path(item) for item in sys.argv[1:7]))
    with Path(sys.argv[7]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
