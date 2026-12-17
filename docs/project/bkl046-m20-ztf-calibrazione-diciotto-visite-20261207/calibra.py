"""Held-quadrant stellar photometric check for the 18 M20 ZTF visits."""
import ast
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import runpy
import sys


SHAPE="BKL046-ZTF-M20-PS1-PSF-20261207/misura.py"
GRID="BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207/copertura.py"
CAT="BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207/ps1.csv"
ASTROMETRY="BKL046-ZTF-M20-PS1-Controllo-Astrometrico-20261207/riscontro.json"
SCALES="BKL046-ZTF-Fondo-Contrasti-Osservati-20261207/contrasti.py"
WIDE="BKL046-M20-Visite-Archiviate-2019-20261207/verifica.py"
ALIGN="BKL046-ZTF-Flat-Substitution-20261207/misura.py"
MAY_JULY="BKL046-M20-Nuove-Visite-20261207/riscontro.json"
JUNE04="BKL046-M20-Mappa-Deficit-ZTF-20261207/candidata.json"
JUNE14="BKL046-M20-Copertura-Otto-Visite-20261207/candidata-14-giugno.json"
PINS={
    SHAPE:"3b8631cbc9c986ec55d6db4dcd4bb630a5f3c335f459ace806d43da28c7ccce6",
    GRID:"4a7f164a0f614ac9ff94d1f59df9f7e9df3d9b2bd3f764975b86ff1ebe1ae8cd",
    CAT:"f1c3587bc33f4c4614dde2f6bafeae09d9a9f1177eaed95d178c49966af645c8",
    ASTROMETRY:"e2445ee5900e8b7a49798226bd1b9458ebc6e52a1bd4e4ece6c52145914ae311",
    SCALES:"59fb95288386371cad68f71a4d7beca619b1e3a7ccd5f6e1db892a4d4357cc5a",
    WIDE:"432b96e7d002421a610a28e451315ba99159245b041361bc916cbde60462f447",
    ALIGN:"596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca",
    MAY_JULY:"f72c7a5164529322deca6b0bbcc269e1945d96d49bce4c1c5f12c7efff23c8a1",
    JUNE04:"4efa57a59e6e46b0b06fcc0d2bf80315cf4a167c3f82daa96f7492493d65a100",
    JUNE14:"0659a06b63b206a60e91fce8b2663398157ecb69429b8744bf65949f8c2346fe",
}
REFERENCE="20180619292442"


def need(condition,message):
    if not condition:
        raise ValueError(message)


def pinned(path,want):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==want,"SOURCE:"+path.name)
    return raw


def local_inputs(root,archive):
    base="BKL046-M20-Nuove-Visite-20261207"
    old="BKL046-ZTF-M20-Coppia-Indipendente-20261207"
    for ref,item in json.loads(pinned(root/MAY_JULY,PINS[MAY_JULY]))["results"].items():
        yield ref,archive/base/item["asset"],item["sha256"],\
            archive/old/f"ztf_{ref}_000282_zr_c08_o_q1_mskimg.fits",item["maskSha256"],item["nativeOffset"]
    base="BKL046-M20-Nuove-Visite-Giugno-20261207"
    for key in (JUNE04,JUNE14):
        item=json.loads(pinned(root/key,PINS[key]))
        image,mask=[item["products"][k] for k in ("science","mask")]
        yield item["ref"],archive/base/image["name"],image["sha256"],\
            archive/base/mask["name"],mask["sha256"],item["nativeOffset"]


def all_visits(root,archive,np,tools,visits):
    """Yield id, image, DQ, WCS and header zero point with all input pins checked."""
    fits,WCS=tools["fits"],tools["WCS"]
    pinned(root/SCALES,PINS[SCALES])
    scales=runpy.run_path(str(root/SCALES))["scales"]
    info,_=scales(root/"BKL046-ZTF-Filamenti-Forma-Maschera-20261207/fonti","M20",
                   tools["acquisition"],[entry[0] for entry in visits],fits,np)
    for (ref,wcs,image,dq),entry in zip(visits,info,strict=True):
        need(ref==entry["id"],"ORIGINAL_VISIT_ORDER")
        yield ref,image,dq,wcs,entry["magZP"]
    pinned(root/ALIGN,PINS[ALIGN])
    offset=runpy.run_path(str(root/ALIGN))["offset_from_wcs"]
    for ref,science,science_hash,mask,mask_hash,origin in local_inputs(root,archive):
        with fits.open(BytesIO(pinned(science,science_hash)),memmap=False) as ff, \
             fits.open(BytesIO(pinned(mask,mask_hash)),memmap=False) as mf:
            image,h=ff[0].data,ff[0].header
            dq,m=mf[0].data,mf[0].header
            exp=f"ztf_{ref}_000282_zr_c08_o.fits"
            need(h["ORIGNAME"]==m["ORIGNAME"]==exp and h["FILTER"]=="ZTF_r" and h["EXPTIME"]==30.
                 and abs(h["OBSJD"]-m["OBSJD"])<1e-8,"ADDED_VISIT_IDENTITY")
            x,y,error=offset(m,h,image.shape,WCS,np)
            need([x,y]==origin and error<=0.001,"ADDED_VISIT_WCS")
            yield ref,image,dq[y:y+image.shape[0],x:x+image.shape[1]],WCS(h).celestial,float(h["MAGZP"])
    pinned(root/WIDE,PINS[WIDE])
    wide=runpy.run_path(str(root/WIDE))
    refs,files=wide["roster"](root)
    for ref in refs:
        image,dq,wcs,h,_=wide["aligned"](root,files,ref,np,fits,WCS)
        yield ref,image,dq,wcs,float(h["MAGZP"])


def measure(root,work,archive):
    source=pinned(root/GRID,PINS[GRID]).decode("utf-8-sig")
    record=json.loads(pinned(root/ASTROMETRY,PINS[ASTROMETRY]))
    ids={row["id"] for row in record["result"]["stars"]}
    cat=[r for r in csv.DictReader(StringIO(pinned(root/CAT,PINS[CAT]).decode("utf-8-sig"))) if r["objID"] in ids]
    need(len(cat)==len(ids)==111,"STAR_HANDOFF")
    tree=ast.parse(pinned(root/SHAPE,PINS[SHAPE]))
    parts=[body for body in ast.walk(tree) if isinstance(body,ast.FunctionDef)
           and body.name in ("aperture_fraction","shape")]
    need(len(parts)==2,"APERTURE_DRIVER")
    final=next(node for node in parts if node.name=="shape").body[-1]
    need(isinstance(final,ast.Return) and isinstance(final.value,ast.Tuple),"APERTURE_INTERFACE")
    final.value.elts[0].keywords.append(ast.keyword(arg="flux3And5",value=ast.parse("[flux[2],flux[3]]",mode="eval").body))
    decoded=compile(ast.fix_missing_locations(ast.Module(body=parts,type_ignores=[])),str(root/SHAPE),"exec")
    evidence={}

    def compare(np,tools,visits,anchor):
        from astropy.coordinates import SkyCoord
        from astropy.wcs.utils import proj_plane_pixel_scales
        namespace=dict(np=np,proj_plane_pixel_scales=proj_plane_pixel_scales,need=need)
        exec(decoded,namespace)
        positions={star["objID"]:SkyCoord(float(star["raMean"]),float(star["decMean"]),unit="deg") for star in cat}
        points={sid:tuple(float(q) for q in anchor.world_to_pixel(coord)) for sid,coord in positions.items()}
        magnitude={}
        for ref,image,dq,wcs,zp in all_visits(root,archive,np,tools,visits):
            need(np.isfinite(zp) and ref not in magnitude,"VISIT_SCOPE")
            phot={}
            for sid,coord in positions.items():
                shape,reason=namespace["shape"](image,wcs,coord,
                    lambda u,v:(dq[v,u].astype(np.uint16)&(65535^2050))==0)
                if reason is None and min(shape["flux3And5"])>0:
                    phot[sid]=(zp-2.5*np.log10(shape["flux3And5"])).tolist()
            magnitude[ref]=phot
        need(len(magnitude)==18 and REFERENCE in magnitude,"TOTAL_VISITS")
        common=sorted(set.intersection(*(set(phot) for phot in magnitude.values())))
        need(len(common)>=80,"ALL_VISIT_STELLAR_SUPPORT")
        xy=np.array([points[sid] for sid in common])
        groups=(xy[:,0]>=np.median(xy[:,0])).astype(int)+2*(xy[:,1]>=np.median(xy[:,1])).astype(int)
        z=(xy-xy.mean(axis=0))/xy.std(axis=0)
        design=np.column_stack((np.ones(len(common)),z))

        def summary(v):
            return dict(median=float(np.median(v)),medianAbs=float(np.median(abs(v))),p90Abs=float(np.percentile(abs(v),90)))

        def run(delta):
            grey=np.empty_like(delta)
            plane=np.empty_like(delta)
            fits=[]
            for g in range(4):
                train=groups!=g
                need((~train).sum()>=8 and np.linalg.matrix_rank(design[train])==3,"HOLDOUT_SCOPE")
                offset=np.median(delta[train])
                coef=np.linalg.lstsq(design[train],delta[train],rcond=None)[0]
                grey[~train]=delta[~train]-offset
                plane[~train]=delta[~train]-design[~train]@coef
                fits.append(dict(quadrant=g,stars=int((~train).sum()),greyOffset=float(offset),
                                 grey=summary(grey[~train]),plane=summary(plane[~train])))
            return dict(header=summary(delta),greyHeld=summary(grey),planeHeld=summary(plane),folds=fits)

        ref=np.array([magnitude[REFERENCE][sid] for sid in common])
        reports={}
        for day,phot in magnitude.items():
            if day==REFERENCE:
                continue
            delta=np.array([phot[sid] for sid in common])-ref
            reports[day]=dict(aperture3=run(delta[:,0]),aperture5=run(delta[:,1]),
                              apertureResponseTerm=summary(delta[:,0]-delta[:,1]))
        evidence.update(jointStars=len(common),usableStarsByVisit={day:len(phot) for day,phot in magnitude.items()},
                        heldQuadrants=[int((groups==g).sum()) for g in range(4)],comparisons=reports)

    hook="        coverage={}"
    need(source.count(hook)==1,"GRID_INTERFACE")
    source=source.replace(hook,"        compare(np,tools,visits,anchor)\n"+hook)
    scope=dict(__name__="m20_zp",compare=compare)
    exec(compile(source,str(root/GRID),"exec"),scope)
    scope["main"](root,work)
    need(len(evidence["comparisons"])==17,"RESULT_ROSTER")
    return dict(schema="BKL046_M20_EIGHTEEN_VISIT_STELLAR_ZERO_POINT_V1",pins=PINS,
                referenceVisit=REFERENCE,result=evidence,diffuseCalibrationQualified=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=measure(*(Path(item) for item in sys.argv[1:4]))
    with Path(sys.argv[4]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
