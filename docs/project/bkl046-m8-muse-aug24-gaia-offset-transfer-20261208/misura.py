"""Test a frozen MUSE translation on the disjoint August 24 Gaia cohort."""
from hashlib import file_digest
import json
from pathlib import Path
import sys
import csv
from io import StringIO

from seleziona import PIN,read

SELECTION="9c037b7eab55d257b413b24bb2fc6a21e5b24787440b53cc4b790f8ef401da40"
FILES={
    "4066021315519309696":"baf3afb28dcde355e1126cfbf508a0fc87305b37888240a68b327f967c60e423",
    "4066021422916127616":"3c2ba31e20052034d4714be298057ba0496f6d9f2cd30ae79fafb5a258738170",
}


def main(runtime,parent,cubes,output):
    home=Path(__file__).parent
    policy=json.loads(read(home/"protocollo.json",PIN))
    frozen=json.loads(read(home/"selezione.json",SELECTION))
    assert not frozen["heldImageRead"] and frozen["product"]==policy["product"]
    assert {row["sourceId"] for row in frozen["chosen"]}==FILES.keys()
    cfg=json.loads(read(parent/"protocollo.json",policy["corePolicySha256"]))
    old=read(parent/"misura.py",policy["coreCodeSha256"])
    core=dict(__name__="m8_core",__file__=str(parent/"misura.py"))
    exec(compile(old,core["__file__"],"exec"),core)
    step=policy["fineDetectorGridStepArcsec"]
    radius=round(policy["fineDetectorGridExtentArcsec"]/step)
    cfg["centroidGridArcsec"]=[round(i*step,3) for i in range(-radius,radius+1)]
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy import units as u
    from astropy.wcs import WCS

    entries=list(csv.DictReader(StringIO(read(parent/"sorgenti"/"gaia.csv",policy["catalogSha256"]).decode("ascii"))))
    region=SkyCoord([float(row["ra"]) for row in entries],[float(row["dec"]) for row in entries],unit="deg")
    years=(frozen["epochMjd"]-(2457388.5-2400000.5))/365.25
    motion=np.array([[float(row[k]) if row[k] else 0. for k in ("pmra","pmdec")] for row in entries])
    region=region.spherical_offsets_by(motion[:,0]*years*u.mas,motion[:,1]*years*u.mas)
    records=[]
    for row in frozen["chosen"]:
        sid=row["sourceId"]
        anchor=SkyCoord(row["raDeg"],row["decDeg"],unit="deg")
        east,north=frozen["fixedEastNorthArcsec"]
        shifted=anchor.spherical_offsets_by(east*u.arcsec,north*u.arcsec)
        path=cubes/(sid+".fits")
        with path.open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==FILES[sid]
        with fits.open(path,memmap=True) as hdus:
            meta,data,var=hdus[0].header,hdus["DATA"],hdus["STAT"]
            header=data.header
            assert meta["ARCFILE"]==policy["product"]+".fits" and meta["INSTRUME"]=="MUSE"
            assert abs(meta["MJD-OBS"]-frozen["epochMjd"])<1e-6
            assert data.shape==var.shape and header["CTYPE3"]=="AWAV"
            projection=WCS(header).celestial
            axes=np.linalg.svd(projection.pixel_scale_matrix,compute_uv=False)*3600
            assert axes[0]/axes[1]<1.01
            scale=float(np.sqrt(axes[0]*axes[1]))
            wave=header["CRVAL3"]+(np.arange(1,data.shape[0]+1)-header["CRPIX3"])*header["CD3_3"]
            bands={}
            for tag,(lo,hi) in zip(("blue","red","held"),policy["bandsAirAngstrom"],strict=True):
                selected=(wave>=lo)&(wave<=hi)
                assert selected.sum()>=16
                flux,variance=data.data[selected],var.data[selected]
                good=np.isfinite(flux).all(axis=0)&np.isfinite(variance).all(axis=0)&(variance>0).all(axis=0)
                bands[tag]=(np.mean(np.where(np.isfinite(flux),flux,0),axis=0,dtype=np.float64),good)
            def profiles(sky):
                point=projection.world_to_pixel(sky)
                return {tag:core["measure"](np,image,valid,point,scale,cfg) for tag,(image,valid) in bands.items()}

            a,b=profiles(anchor),profiles(shifted)
            controls=[]
            for offset in cfg["controlOffsetsEastArcsec"]:
                blank=shifted.spherical_offsets_by(offset*u.arcsec,0*u.arcsec)
                if np.any(blank.separation(region).arcsec<=cfg["fittingRadiusArcsec"]):
                    controls.append(dict(offsetEastArcsec=offset,status="REJECT_CATALOGUE_SOURCE"))
                    continue
                many=profiles(blank)
                ok=all("peakOverRobustAnnulus" in x for x in many.values())
                controls.append(dict(offsetEastArcsec=offset,status="EVALUATED" if ok else "INSUFFICIENT_SUPPORT",
                                     profiles=many,passes=core["stable"](many,cfg)))
            records.append(dict(sourceId=sid,nominal=a,shifted=b,nominalPass=core["stable"](a,cfg),
                                shiftedPass=core["stable"](b,cfg),controls=controls))
    checked=[c for row in records for c in row["controls"] if c["status"]=="EVALUATED"]
    n_pass=sum(row["shiftedPass"] for row in records)
    qualified=(n_pass>=policy["minimumAcceptedHeldCores"] and len(checked)>=policy["minimumEvaluatedControlOffsets"]
               and not any(c["passes"] for c in checked))
    result=dict(schema="BKL046_M8_MUSE_AUG24_OFFSET_TRANSFER_V1",protocolSha256=PIN,selectionSha256=SELECTION,rows=records,
                fixedEastNorthArcsec=frozen["fixedEastNorthArcsec"],testedSources=len(records),acceptedShiftedCores=n_pass,
                evaluatedControls=len(checked),passingControls=sum(c["passes"] for c in checked),pointingCriterionMet=qualified,
                diffusePsfVerified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))