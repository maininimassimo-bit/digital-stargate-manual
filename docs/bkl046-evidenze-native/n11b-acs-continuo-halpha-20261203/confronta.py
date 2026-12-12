import json
from hashlib import sha256
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def check(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Different source {path.name}")
    return raw


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    loader=archive/"BKL046-N11-DeMCELS-sensibilita-PSF-20261203"/"verifica.py"
    source=check(loader,"20385a0513c0246d25161b143a8609ee3c629cf339804cde3926fdcca1b03458")
    front,found,_=source.decode().partition("    observations = []")
    if not found:
        raise ValueError("Frozen DeMCELS data boundary absent")
    ns={"__file__":str(loader)}
    args=sys.argv
    try:
        sys.argv=[str(loader),str(directory),str(runtime),str(support),str(archive)]
        exec(compile(front+"    return locals()\n",str(loader),"exec"),ns)
        loaded=ns["main"]()
    finally:
        sys.argv=args

    np,fits,WCS=(loaded[k] for k in ("np","fits","WCS"))
    sky,clear=loaded["grids"]["N11B"]
    radius,ring=(loaded[k] for k in ("radius","ring"))
    cutouts=json.loads(check(directory/"ritagli.json","11da0b95904ab8157920d4a87afb9749bcb9fe051aaa031dae583a88ec1494b2"))
    curves=json.loads(check(directory/"passabande.json","b9606c2680b427bbecd127d4264c744d11e8811870248600d2c45b584ad46580"))
    filters=("F550M","F658N","F660N","F814W")
    if len(cutouts)!=16 or len(curves)!=4:
        raise ValueError("Unexpected archive inventory")
    cutmap={(r["dataset"],r["extension"]):r for r in cutouts}
    curvemap={}
    for item in curves:
        band=Path(item["name"]).stem
        doc=ET.fromstring(check(directory/item["name"],item["sha256"]))
        meta={r.attrib.get("name"):r.attrib.get("value") for r in doc.findall(".//{*}PARAM")}
        if meta["filterID"]!="HST/ACS_WFC."+band or meta["WavelengthUnit"]!="Angstrom":
            raise ValueError("Unexpected bandpass definition")
        xy=np.array([[float(val.text) for val in r] for r in doc.findall(".//{*}TR")])
        wave,t=np.transpose(xy[np.argsort(xy[:,0])])
        if np.any(np.diff(wave)<=0) or not np.isfinite(t).all() or np.any(t<0):
            raise ValueError("Malformed ACS bandpass")
        integrand=t*wave
        norm=np.trapezoid(integrand,wave)
        slope=np.trapezoid((wave-6564.61)/1000*integrand,wave)/norm
        curvemap[band]=(wave,integrand,norm,slope)

    calibrated={}
    metadata=[]
    for visit in ("01","02"):
        channels=[]
        for band in filters:
            dataset=f"hst_9419_{visit}_acs_wfc_{band.lower()}"
            opened={}
            for ext in ("SCI","WHT"):
                row=cutmap[dataset,ext]
                p=directory/row["name"]
                raw=check(p,row["sha256"])
                if len(raw)!=row["bytes"] or row["extension"]!=ext:
                    raise ValueError("Unexpected cutout metadata")
                with fits.open(p,memmap=False) as hdus:
                    h=hdus[0]
                    if len(hdus)!=1 or h.shape!=(416,416):
                        raise ValueError("Unexpected FITS cutout")
                    opened[ext]=(h.header.copy(),h.data.astype(float,copy=True))
            header,sci=opened["SCI"]
            wht_header,wht=opened["WHT"]
            wcs=WCS(header).celestial
            if header["BUNIT"]!="ELECTRONS/S":
                raise ValueError("Unexpected science units")
            flam=float(header["PHOTFLAM"])
            area=float(np.prod(loaded["proj_plane_pixel_scales"](wcs)*3600))
            px,py=wcs.world_to_pixel(sky)
            weight_x,weight_y=WCS(wht_header).celestial.world_to_pixel(sky)
            if not np.allclose([px,py],[weight_x,weight_y],rtol=0.,atol=1e-8,equal_nan=True):
                raise ValueError("Science and weight pixel addresses differ")
            finite=np.isfinite(px)&np.isfinite(py)
            ix=np.rint(np.where(finite,px,-1)).astype(int)
            iy=np.rint(np.where(finite,py,-1)).astype(int)
            ids=np.flatnonzero(finite&(ix>=0)&(iy>=0)&(ix<sci.shape[1])&(iy<sci.shape[0]))
            ij=iy[ids],ix[ids]
            valid=np.isfinite(sci[ij])&np.isfinite(wht[ij])&(wht[ij]>0)
            flux=np.full(len(radius),np.nan)
            flux[ids[valid]]=sci[ij][valid]*flam/area
            channels.append(flux)
            metadata.append(dict(dataset=dataset,photflam=flam,pixelArea=area,validPoints=int(valid.sum())))
        calibrated[visit]=np.array(channels)

    resolved=[]
    wavelengths=np.array([6549.86,6564.61,6585.27])
    for velocity in (250.,300.,350.):
        lam=wavelengths*(1+velocity/299792.458)
        matrix=[]
        for band in filters:
            wave,weighted,norm,slope=curvemap[band]
            r=np.interp(lam,wave,weighted,left=0,right=0)/norm
            matrix.append([1.,slope,50.*r[1],50.*(r[2]+r[0]/2.96)])
        condition=float(np.linalg.cond(matrix))
        if condition>30:
            raise ValueError("Unreliable narrowband separation matrix")
        ld=np.linalg.inv(matrix)
        maps={visit:ld@data for visit,data in calibrated.items()}
        for tile in ("LMC_c01_T11","LMC_c01_T12"):
            published=loaded["sample"](loaded["modes"]["N11B",tile]["ha_sub_r"])
            valid=clear&np.isfinite(published)&np.logical_and.reduce([np.isfinite(v).all(axis=0) for v in maps.values()])
            for rad in (3,5):
                ap=radius<=rad
                on,off=ap&valid,ring&valid
                cov=[float(on.sum()/ap.sum()),float(off.sum()/ring.sum())]
                record=dict(tile=tile,radius=rad,velocity=velocity,matrixCondition=condition,support=cov,passes=min(cov)>=.5)
                if record["passes"]:
                    score=lambda v:float(np.mean(v[on])-np.median(v[off]))
                    record["decamNominal"]=score(published)*2.4e-18/.27**2
                    record["acs"]={visit:dict(continuumDensity=score(values[0]),extractedHalpha=score(values[2])*50,
                                     extractedNii6583=score(values[3])*50,narrowbandPreSubtract=score(calibrated[visit][1]))
                                   for visit,values in maps.items()}
                resolved.append(record)
    result=dict(schema="BKL046_N11B_ACS_CONTINUUM_AND_LINE_SEPARATION_V1",
                archiveInputs=metadata,rows=resolved,continuumModel="Linear in flux density over four filter responses",
                niiDoublet6583To6548=2.96,bandpassShapeSource="SVO nominal ACS/WFC",
                cutoutsWeightGated=True,psfMatchingPerformed=False,physicalFluxQualified=False,nativeExecutions=0)
    with (directory/"confronto.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    for record in resolved:
        print(record)


if __name__=="__main__":
    main()

