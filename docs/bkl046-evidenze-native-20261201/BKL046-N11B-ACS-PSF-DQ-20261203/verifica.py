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
    if len(sys.argv) not in (4,5) or (len(sys.argv)==5 and sys.argv[4]!="--pilot"):
        raise ValueError("Expected output, runtime, archive, and optional --pilot")
    directory,runtime,archive=map(Path,sys.argv[1:4])
    pilot=len(sys.argv)==5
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
    if pilot:
        manifest=(directory/"flc"/"j8dj01wlq_flc.fits.json").read_bytes()
        acquisition={"products":[json.loads(manifest)]}
    else:
        manifest=(directory/"acquisizione.json").read_bytes()
        acquisition=json.loads(manifest)
        if acquisition["schema"]!="BKL046_N11B_ACS_MAST_FLC_ACQUISITION_V1" or len(acquisition["products"])!=18:
            raise ValueError("Unexpected acquisition scope")
    yy,xx=np.mgrid[-7:8,-7:8]
    squared=xx**2+yy**2
    circle=squared<=49
    core=squared<=9
    annulus=squared>=25
    measures=[]
    for product in acquisition["products"]:
        filename,visit=product["name"],product["visit"]
        path=directory/"flc"/filename
        with path.open("rb") as stream:
            digest=file_digest(stream,"sha256").hexdigest()
        if path.stat().st_size!=product["byteLength"] or digest!=product["sha256"]:
            raise ValueError(f"Archived detector input differs: {filename}")
        with fits.open(path,mode="readonly",memmap=True,do_not_scale_image_data=True) as hd:
            ph=hd[0].header
            exposure_epoch=Time((ph["EXPSTART"]+ph["EXPEND"])/2,format="mjd",scale="utc").jyear
            for source_id in target_ids:
                row=catalog[source_id]
                sky=SkyCoord(float(row["ra"])*u.deg,float(row["dec"])*u.deg)
                dt=exposure_epoch-float(row["ref_epoch"])
                moved=sky.spherical_offsets_by(float(row["pmra"])*dt*u.mas,float(row["pmdec"])*dt*u.mas)
                x_ref,y_ref=ref.world_to_pixel(moved)
                dx,dy=shifts[visit][source_id]
                shifted=ref.pixel_to_world(x_ref+dx,y_ref+dy)
                scans={}
                for label,coord in (("Gaia",moved),("registeredHla",shifted)):
                    for chip in (1,2):
                        sci=hd["SCI",chip]
                        dq=hd["DQ",chip]
                        wcs=WCS(sci.header,hd)
                        try:
                            px,py=map(float,wcs.world_to_pixel(coord))
                        except NoConvergence:
                            continue
                        if not np.isfinite([px,py]).all():
                            continue
                        x,y=round(px),round(py)
                        if not (7<=x<sci.header["NAXIS1"]-7 and 7<=y<sci.header["NAXIS2"]-7):
                            continue
                        if label in scans:
                            raise ValueError(f"Ambiguous chip mapping {filename} {source_id}")
                        section=(slice(y-7,y+8),slice(x-7,x+8))
                        values=np.asarray(sci.section[section],dtype=float)*sci.header.get("BSCALE",1)+sci.header.get("BZERO",0)
                        flags=np.asarray(dq.section[section],dtype=np.int64)*dq.header.get("BSCALE",1)+dq.header.get("BZERO",0)
                        if values.shape!=squared.shape or flags.shape!=values.shape or not np.isfinite(values).all():
                            raise ValueError(f"Malformed detector stamp {filename} {source_id}")
                        peak_y,peak_x=np.unravel_index(np.argmax(np.where(circle,values,-np.inf)),values.shape)
                        peak_distance=float(np.hypot(x+peak_x-7-px,y+peak_y-7-py))
                        center=float(np.median(values[annulus]))
                        noise=float(1.4826*np.median(np.abs(values[annulus]-center)))
                        prominence=float(values[peak_y,peak_x]-center)
                        scans[label]=dict(chip=chip,x=px,y=py,peakDistancePixels=peak_distance,
                                          peakExcessElectrons=prominence,localRobustScatterElectrons=noise,
                                          brightPeakAtPredictedCenter=peak_distance<=2.0 and prominence>=max(10*noise,20),
                                          fullWell256Core=int(np.count_nonzero(((flags&256)!=0)&core)),
                                          fullWell256Radius7=int(np.count_nonzero(((flags&256)!=0)&circle)),
                                          adc2048Core=int(np.count_nonzero(((flags&2048)!=0)&core)),
                                          adc2048Radius7=int(np.count_nonzero(((flags&2048)!=0)&circle)),
                                          coreOtherFlags=int(np.count_nonzero(((flags&~2304)!=0)&core)))
                measures.append(dict(file=filename,visit=visit,band=product["band"],sourceId=source_id,
                                     calibrationVersion=ph.get("CAL_VER"),scans=scans))
    if len(measures)!=len(acquisition["products"])*len(target_ids):
        raise ValueError("Missing exposure-source pair")
    report=dict(schema="BKL046_N11B_ACS_PSF_DETECTOR_DQ_V1",
                acquisitionSha256=sha256(manifest).hexdigest(),pairs=len(measures),measures=measures,
                nativeExecutions=0,empiricalPsfQualified=False)
    report["pilotOnly"]=pilot
    output="riscontro-pilota.json" if pilot else "riscontro.json"
    with (directory/output).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()