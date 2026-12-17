"""Measure repeated spatial support when two frozen ZTF visits are added."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys


AUDIT="BKL046-M20-Copertura-Ripetizioni-4arcsec-20261207/verifica.py"
BASE="BKL046-M20-Copertura-Ripetizioni-4arcsec-20261207/riscontro.json"
ACQ="BKL046-M20-Nuove-Visite-20261207/riscontro.json"
MASKED="BKL046-M20-ZTF-Convoluzione-Maschera-20261207/verifica.py"
ALIGN="BKL046-ZTF-Flat-Substitution-20261207/misura.py"
GRID="BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207/copertura.py"
PINS={
    AUDIT:"c552790992df18f710a37e2d5f7dede71d0d2f472eacdf3ddb4967e477e090eb",
    BASE:"eda44f2c028cdae237495a7424f27960c0aa88098fbe39f2b083345e834bb713",
    ACQ:"f72c7a5164529322deca6b0bbcc269e1945d96d49bce4c1c5f12c7efff23c8a1",
    MASKED:"9c6d98b68c8ee5359b34738cc8ab72733ab67a64ef2c68220d40913c52886823",
    ALIGN:"596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca",
    GRID:"4a7f164a0f614ac9ff94d1f59df9f7e9df3d9b2bd3f764975b86ff1ebe1ae8cd",
}


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(path,expected):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==expected,"SOURCE:"+path.name)
    return raw


def patch(source,old,new):
    need(source.count(old)==1,"INTERFACE:"+old)
    return source.replace(old,new)


def sampler(root,diagnostics):
    source=pinned(root/MASKED,PINS[MASKED]).decode("utf-8-sig")
    source=patch(source,"(5./2.3548200450309493/scale)**2","(4./2.3548200450309493/scale)**2")
    scope=dict(__name__="m20_new_sample")
    exec(compile(source,str(root/MASKED),"exec"),scope)
    return scope["make_sampler"](None,diagnostics)


def broaden(root,work,assets,science,mask_folder):
    source=pinned(root/AUDIT,PINS[AUDIT]).decode("utf-8-sig")
    base=json.loads(pinned(root/BASE,PINS[BASE]))
    acq=json.loads(pinned(root/ACQ,PINS[ACQ]))["results"]
    pinned(root/ALIGN,PINS[ALIGN])
    align=runpy.run_path(str(root/ALIGN))["offset_from_wcs"]
    pinned(root/GRID,PINS[GRID])
    positions=runpy.run_path(str(root/GRID))["positions"]
    output={}
    diagnostics=[]
    sample=sampler(root,diagnostics)

    def six(previous_callback,extended_callback):
        def compare(np,tools,visits,sky,common,xs,ys,angular,bands):
            from astropy.wcs.utils import proj_plane_pixel_scales
            original=previous_callback(np,tools,visits,sky,common,xs,ys,angular,bands)
            nvisits=list(visits)
            targets=list(angular)
            for ref,item in acq.items():
                mask_path=mask_folder/f"ztf_{ref}_000282_zr_c08_o_q1_mskimg.fits"
                fits,WCS=tools["fits"],tools["WCS"]
                with fits.open(BytesIO(pinned(science/item["asset"],item["sha256"])),memmap=False) as data, \
                     fits.open(BytesIO(pinned(mask_path,item["maskSha256"])),memmap=False) as full:
                    image=data[0].data
                    header=data[0].header
                    metadata=full[0].header
                    need(header["ORIGNAME"]==metadata["ORIGNAME"]
                         and abs(header["OBSJD"]-metadata["OBSJD"])<1e-8,"ADDED_VISIT_LINEAGE")
                    x0,y0,error=align(metadata,header,image.shape,WCS,np)
                    need([x0,y0]==item["nativeOffset"] and error<=0.001,"ADDED_VISIT_WCS")
                    mask=full[0].data[y0:y0+image.shape[0],x0:x0+image.shape[1]]
                    projection=WCS(header).celestial
                    pixel=float(np.sqrt(np.prod(proj_plane_pixel_scales(projection))))*3600
                    fwhm=item["widthQuantiles"][1]
                    _,inside,u,v=positions(np,projection,sky,image.shape)
                    flux=sample(np,image,mask,u,v,inside,pixel,fwhm/2.3548200450309493/pixel)
                    targets.append(flux)
                    nvisits.append((ref,None,None,None))
            output.update(extended_callback(np,tools,nvisits,sky,common,xs,ys,targets,bands))
            return original
        return compare

    source=patch(source,"def audit_callback(reference):","def audit_callback(reference,extend=False):")
    source=patch(source,"if len(visits)!=4 or len(bands)!=3:","if len(visits)!=(6 if extend else 4) or len(bands)!=3:")
    source=patch(source,"for count in (1,2,3,4):","for count in range(1,len(days)+1):")
    source=patch(source,'if by_sample["4"]["cells"]!=276 or by_sample["4"]["shassaPixels"]!=147:',
        'if not extend and (by_sample["4"]["cells"]!=276 or by_sample["4"]["shassaPixels"]!=147):')
    source=patch(source,"coverage_audit=audit_callback(reference),",
                 "coverage_audit=wrap(audit_callback(reference),audit_callback(reference,extend=True)),")
    scope=dict(__name__="m20_six",wrap=six)
    exec(compile(source,str(root/AUDIT),"exec"),scope)
    old=scope["main"](root,work,assets)
    need(old==base and len(diagnostics)==2,"ORIGINAL_AUDIT_REPLAY")
    need(output["vphasCommon"]==base["result"]["vphasCommon"],"VPHAS_SUPPORT_CHANGED")
    growth={}
    for key in ("sampleWise","sameVisitsInCell"):
        growth[key]={}
        for k in ("1","2","3","4"):
            row,previous=output[key][k],base["result"][key][k]
            change={field:row[field]-previous[field] for field in ("cells","shassaPixels")}
            need(min(change.values())>=0,"SUPPORT_DECREASE")
            growth[key][k]=change
    return dict(schema="BKL046_M20_4ARCSEC_SIX_VISIT_COVERAGE_V1",pins=PINS,
                requiredShassaPixels=250,minSamplesPerCell=20,additionalVisits=list(acq),
                additionalMaskDiagnostics=dict(zip(acq,diagnostics,strict=True)),
                result=output,growth=growth,commonPhotometryRun=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=broaden(*(Path(item) for item in sys.argv[1:6]))
    with Path(sys.argv[6]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
