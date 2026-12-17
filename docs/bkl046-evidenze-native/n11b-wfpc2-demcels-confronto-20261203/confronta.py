from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


def main():
    directory,runtime,support,archive = map(Path,sys.argv[1:])
    loader = archive/"BKL046-N11-DeMCELS-sensibilita-PSF-20261203"/"verifica.py"
    source = loader.read_bytes()
    if sha256(source).hexdigest()!="20385a0513c0246d25161b143a8609ee3c629cf339804cde3926fdcca1b03458":
        raise ValueError("Frozen DeMCELS loader changed")
    front,found,_ = source.decode().partition("    observations = []")
    if not found:
        raise ValueError("Frozen loader data boundary absent")
    ns={"__file__":str(loader)}
    args=sys.argv
    try:
        sys.argv=[str(loader),str(directory),str(runtime),str(support),str(archive)]
        exec(compile(front+"    return locals()\n",str(loader),"exec"),ns)
        loaded=ns["main"]()
    finally:
        sys.argv=args

    np = loaded["np"]
    radius,ring = loaded["radius"],loaded["ring"]
    sky,clear = loaded["grids"]["N11B"]
    hst_path = directory/"N11B-6698-F656N.fits"
    inputs = {
        hst_path:"592eedab1386706c6208964b8e08e91076b5c081e5cf38e6fb27f0ba1228b3dc",
        directory/"N11B-hla-response.xml":"6fd6c079ca9dcc7e0ac4c18e685e1763f98fa190feb6685a618054c3499eedd9",
    }
    for file,pin in inputs.items():
        with file.open("rb") as stream:
            if file_digest(stream,"sha256").hexdigest()!=pin:
                raise ValueError(f"Different HLA input {file.name}")
    with loaded["fits"].open(hst_path,memmap=True) as hdus:
        primary=hdus[0].header
        if [primary[k] for k in ("TELESCOP","INSTRUME","PROPOSID","FILTNAM1","EXPTIME","NDRIZIM")]!=["HST","WFPC2",6698,"F656N",1000.,8]:
            raise ValueError("HLA product identity or context scope differs")
        provenance=[primary[f"D{i:03d}DATA"].split("_")[0] for i in range(1,9)]
        if provenance!=["u3me0101r"]*4+["u3me0102r"]*4:
            raise ValueError("Unexpected order of the WFPC2 context bits")
        sci=hdus["SCI"]
        weight=hdus["WHT"].data
        context=hdus["CTX"].data
        if sci.header["BUNIT"]!="COUNTS/S" or not sci.shape==weight.shape==context.shape:
            raise ValueError("Unexpected extension units or shape")
        wcs=loaded["WCS"](sci.header).celestial
        scale=float(np.sqrt(np.prod(loaded["proj_plane_pixel_scales"](wcs)*3600)))
        px,py=wcs.world_to_pixel(sky)
        finite=np.isfinite(px)&np.isfinite(py)
        ix=np.rint(np.where(finite,px,-1)).astype(int)
        iy=np.rint(np.where(finite,py,-1)).astype(int)
        found=np.flatnonzero(finite&(ix>=0)&(iy>=0)&(ix<sci.shape[1])&(iy<sci.shape[0]))
        signal=np.asarray(sci.data,dtype=float)
        qualified=np.isfinite(signal)&np.isfinite(weight)&(weight>0)
        cover={"any":qualified&(context!=0),"both":qualified&((context&15)!=0)&((context&240)!=0)}
        hst={}
        for mask,keep in cover.items():
            direct=np.full(len(radius),np.nan)
            passed=found[keep[iy[found],ix[found]]]
            direct[passed]=signal[iy[passed],ix[passed]]
            hst[mask,0.]=direct
            for blur in (.7,.9,1.1):
                sigma=blur/np.sqrt(8*np.log(2))/scale
                kernel=loaded["gaussian_filter"]
                coverage=kernel(keep.astype(float),sigma,mode="constant",cval=0.)[iy[found],ix[found]]
                blurred=kernel(np.where(keep,signal,0.),sigma,mode="constant",cval=0.)[iy[found],ix[found]]
                intact=np.isclose(coverage,1.,rtol=0.,atol=1e-10)
                data=np.full(len(radius),np.nan)
                data[found[intact]]=blurred[intact]/coverage[intact]
                hst[mask,blur]=data

    baseline={(row["tile"],row["radius"]):row for row in loaded["reference"]["rows"] if row["field"]=="N11B"}
    rows=[]
    for tile in ("LMC_c01_T11","LMC_c01_T12"):
        products={k:loaded["sample"](entry) for k,entry in loaded["modes"]["N11B",tile].items()}
        ha=products["N662.t030"]
        r=products["r.t060"]
        s=products["N673.t060"]
        reconstruction=ha-(1480*r-160*ha-100*s)/1220
        common=clear&np.logical_and.reduce([np.isfinite(v) for v in products.values()])
        for r_arcsec in (3,5):
            aperture=radius<=r_arcsec
            for (context_mode,blur),hst_data in hst.items():
                points=common&np.isfinite(hst_data)
                on,off=aperture&points,ring&points
                coverage=[float(on.sum()/aperture.sum()),float(off.sum()/ring.sum())]
                result=dict(tile=tile,radius=r_arcsec,context=context_mode,hstAddedFwhm=blur,support=coverage,
                            supportEqualsEarlier=coverage==baseline[tile,r_arcsec]["support"],passes=min(coverage)>=.5)
                if result["passes"]:
                    score=lambda img:float(np.mean(img[on])-np.median(img[off]))
                    contrasts=dict(hst=score(hst_data),published=score(products["ha_sub_r"]),
                                   rawN662=score(ha),eq6=score(reconstruction))
                    result["contrast"]=contrasts
                    result["signAgreement"]=bool(np.sign(contrasts["hst"])==np.sign(contrasts["published"]))
                rows.append(result)
    report=dict(schema="BKL046_N11B_HLA_DEMCELS_CONTRAST_V1",hstInputs={file.name:pin for file,pin in inputs.items()},
                hstExposureRoots=sorted(set(provenance)),pixelScaleArcsec=scale,rows=rows,
                independentInstruments=True,independentHstVisits=1,commonPsfQualified=False,
                absoluteFluxCompared=False,nativeExecutions=0)
    with (directory/"confronto.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    for result in rows:
        print(result)


if __name__=="__main__":
    main()

