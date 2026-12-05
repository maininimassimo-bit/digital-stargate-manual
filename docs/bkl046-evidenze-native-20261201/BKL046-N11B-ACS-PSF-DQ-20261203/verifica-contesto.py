import csv
from hashlib import file_digest,sha256
import io
import json
from pathlib import Path
import sys


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen input differs: {path.name}")
    return raw


def main():
    directory,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import NoConvergence,WCS

    gaia=checked(archive/"BKL046-N11B-ACS-PSF-Gaia-20261203"/"gaia-dr3.csv",
                 "b72dd0ec53e6ca2276bd60eab696a01dbc07e89194f91cc39b0e3aae366582ad")
    catalog={row["source_id"]:row for row in csv.DictReader(io.StringIO(gaia.decode("utf-8-sig")))}
    images=archive/"BKL046-N11B-HST-copertura-continuo-20261203"
    ref_path=images/"hst_9419_01_acs_wfc_f550m-SCI.fits"
    checked(ref_path,"ee39572e01e2e1f9bcfb3e797b1354b1f81e3e5bca5d5c25cfce11c6d9879b89")
    ref=WCS(fits.getheader(ref_path)).celestial
    offset_sources={
        "01":("BKL046-N11B-ACS-Gaia-astrometria-assoluta-20261203","198b56218149eab347f4e6650ff1e93e3e604a7c25754d590a3dd0a826f43368"),
        "02":("BKL046-N11B-ACS-Gaia-controllo-visita02-20261203","284894f8f29a15eee1d5311f16f0bd23dd04e73f7c09c73a5ff9a54ff09c0910"),
    }
    shifts={}
    for visit,(folder,digest) in offset_sources.items():
        registration=json.loads(checked(archive/folder/"riscontro.json",digest))
        if not registration["observed"]["predeclaredGatePassed"]:
            raise ValueError("Astrometric fit not qualified")
        shifts[visit]={source_id:fold["shiftPixels"] for fold in registration["observed"]["folds"]
                       for source_id in fold["heldOutMatchedIds"]}

    target_ids=("4662155977262804480","4662155977262805504","4662155977299073920")
    metadata=checked(images/"acquisizione.json","1c6f22073eb77e8f171debc524366f69d71c330a2b1d657e61966c72505b2405")
    inputs=json.loads(metadata)
    products=[row for row in inputs if row["name"].startswith("hst_9419_")]
    if len(products)!=8:
        raise ValueError("Unexpected mosaic count")
    rows=[]
    for product in products:
        path=images/product["name"]
        visit=path.name.split("_")[2]
        with path.open("rb") as stream:
            digest=file_digest(stream,"sha256").hexdigest()
        if path.stat().st_size!=product["bytes"] or digest!=product["sha256"]:
            raise ValueError(f"Original mosaic bytes differ: {path.name}")
        with fits.open(path,memmap=True,do_not_scale_image_data=True) as hd:
            ph=hd[0].header
            data=[ph[key] for key in sorted(ph.keys()) if len(key)==8 and key.startswith("D")
                  and key[1:4].isdigit() and key.endswith("DATA")]
            if len(data) not in (4,6) or hd["CTX"].header["NAXIS"]!=2 or len(set(data))!=len(data):
                raise ValueError("Context mapping needs different handling")
            original_calibration=sorted(set(str(row["CAL_VER"]).strip() for row in hd["HDRTAB"].data))
            t=Time((ph["EXPSTART"]+ph["EXPEND"])/2,format="mjd",scale="utc").jyear
            wcs=WCS(hd["SCI"].header).celestial
            for source_id in target_ids:
                row=catalog[source_id]
                sky=SkyCoord(float(row["ra"])*u.deg,float(row["dec"])*u.deg)
                dt=t-float(row["ref_epoch"])
                moved=sky.spherical_offsets_by(float(row["pmra"])*dt*u.mas,float(row["pmdec"])*dt*u.mas)
                rx,ry=ref.world_to_pixel(moved)
                dx,dy=shifts[visit][source_id]
                pixel=wcs.world_to_pixel(ref.pixel_to_world(rx+dx,ry+dy))
                x,y=map(lambda p:round(float(p)),pixel)
                window=(slice(y-3,y+4),slice(x-3,x+4))
                ctx=np.asarray(hd["CTX"].section[window],dtype=np.int64)
                exp=np.asarray(hd["EXP"].section[window],dtype=float)
                if ctx.shape!=(7,7) or exp.shape!=ctx.shape or (ctx<0).any() or (ctx>=(1<<len(data))).any():
                    raise ValueError("CTX sample is malformed")
                matrix=[dict(inputImage=name,central=bool(ctx[3,3]&(1<<i)),
                             neighborhoodPixels=int(np.count_nonzero(ctx&(1<<i))))
                        for i,name in enumerate(data)]
                rows.append(dict(mosaic=path.name,sourceId=source_id,centerPixel=[x,y],contextBits=int(ctx[3,3]),
                                 centralExposureSeconds=float(exp[3,3]),calibrationVersions=original_calibration,
                                 contributingInputs=[m for m in matrix if m["neighborhoodPixels"]]))
    report=dict(schema="BKL046_N11B_ACS_HLA_PSF_SOURCE_CONTEXT_V1",rows=rows,sourceCount=len(target_ids),
                hlaMosaics=len(products),nativeExecutions=0)
    with (directory/"riscontro-contesto.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()