"""Measure August 24 MUSE stellar wings with blue-band core predictions."""
import csv
from hashlib import file_digest,sha256
from io import StringIO
import json
from pathlib import Path
import sys

PIN="335b234d2b1ea9990211dbd1f0a52d472dfdd6e2b6cf7a82df235e327324b9d9"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def main(runtime,parent,wing,expanded_path,reserve_path,original,reserve_dir,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    wing_policy=json.loads(read(wing/"protocollo.json",policy["wingPolicySha256"]))
    expanded=json.loads(read(expanded_path,policy["expandedWidthReportSha256"]))
    reserve=json.loads(read(reserve_path,policy["reserveReportSha256"]))
    assert reserve["limitedPointingCriterionMet"] and reserve["combinedAcceptedCores"]==3
    assert reserve["fixedEastNorthArcsec"]==expanded["fixedEastNorthArcsec"]
    code=read(wing/"misura.py",policy["wingExtractorSha256"])
    context=dict(__file__=str(wing/"misura.py"),__name__="m8_wing")
    exec(compile(code,context["__file__"],"exec"),context)
    extract=context["extract"]
    inputs=[(row,base) for rows,base in ((expanded["rows"],original),(reserve["newRows"],reserve_dir)) for row in rows]
    assert {row["sourceId"] for row,_ in inputs}==policy["testFits"].keys()
    sources={row["source_id"]:row for row in csv.DictReader(StringIO(read(parent/"sorgenti"/"gaia.csv",policy["catalogSha256"]).decode("ascii")))}
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy import units as u
    from astropy.wcs import WCS

    results=[]
    for row,folder in inputs:
        sid=row["sourceId"]
        frozen=row["shifted"][policy["fitBand"]]
        assert row["shiftedPass"] and frozen["status"]=="EVALUATED"
        path=folder/(sid+".fits")
        with path.open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==policy["testFits"][sid]
        with fits.open(path,memmap=True) as hdus:
            meta,data,var=hdus[0].header,hdus["DATA"],hdus["STAT"]
            header=data.header
            assert meta["ARCFILE"]==policy["product"]+".fits" and meta["INSTRUME"]=="MUSE"
            assert data.shape==var.shape and header["CTYPE3"]=="AWAV"
            projection=WCS(header).celestial
            axes=np.linalg.svd(projection.pixel_scale_matrix,compute_uv=False)*3600
            assert axes[0]/axes[1]<1.01
            scale=float(np.sqrt(axes[0]*axes[1]))
            wave=header["CRVAL3"]+(np.arange(1,data.shape[0]+1)-header["CRPIX3"])*header["CD3_3"]
            lo,hi=policy["wingsAirAngstrom"]
            planes=(wave>=lo)&(wave<=hi)
            assert planes.sum()==17
            used,variance=data.data[planes],var.data[planes]
            valid=np.isfinite(used).all(axis=0)&np.isfinite(variance).all(axis=0)&(variance>0).all(axis=0)
            image=np.mean(np.where(np.isfinite(used),used,0),axis=0,dtype=np.float64)
            years=(meta["MJD-OBS"]-(2457388.5-2400000.5))/365.25
        source=sources[sid]
        assert float(source["ref_epoch"])==2016.
        nominal=SkyCoord(float(source["ra"]),float(source["dec"]),unit="deg").spherical_offsets_by(
            float(source["pmra"])*years*u.mas,float(source["pmdec"])*years*u.mas)
        east,north=reserve["fixedEastNorthArcsec"]
        center=nominal.spherical_offsets_by(east*u.arcsec,north*u.arcsec)
        star=extract(np,image,valid,projection.world_to_pixel(center),scale,frozen,wing_policy)
        if star["status"]=="EVALUATED":
            assert star["modelCoreFlux"]>0
            star["wingResidualPerStarModelCore"]=[v/star["modelCoreFlux"] for v in star["residualWingFlux"]]
        controls=[]
        for entry in row["controls"]:
            offset=entry["offsetEastArcsec"]
            if entry["status"]!="EVALUATED":
                controls.append(dict(offsetEastArcsec=offset,status="PRIOR_CONTROL_NOT_EVALUATED"))
                continue
            shifted=center.spherical_offsets_by(offset*u.arcsec,0*u.arcsec)
            control=extract(np,image,valid,projection.world_to_pixel(shifted),scale,frozen,wing_policy)
            if control["status"]=="EVALUATED" and star["status"]=="EVALUATED":
                control["wingResidualPerStarModelCore"]=[v/star["modelCoreFlux"] for v in control["residualWingFlux"]]
            controls.append(dict(control,offsetEastArcsec=offset))
        both=len(controls)==2 and star["status"]=="EVALUATED" and all(c["status"]=="EVALUATED" for c in controls)
        surpass=[value>max(abs(c["wingResidualPerStarModelCore"][i]) for c in controls)
                 for i,value in enumerate(star["wingResidualPerStarModelCore"])] if both else None
        results.append(dict(star,sourceId=sid,fitFwhmArcsec=frozen["gaussianFwhmArcsec"],controls=controls,
                            exceedsBothControlMagnitudes=surpass))
    result=dict(schema="BKL046_M8_MUSE_AUG24_WING_TEST_V1",protocolSha256=PIN,rows=results,product=policy["product"],
                blueFitFrozen=True,heldPlaneCount=17,relativeDiffusePsfVerified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))