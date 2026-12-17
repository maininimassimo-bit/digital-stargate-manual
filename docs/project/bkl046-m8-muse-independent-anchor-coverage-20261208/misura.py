"""Check previously accepted MUSE targets in independent exposures."""
import csv
from hashlib import file_digest,sha256
from io import StringIO
import json
from pathlib import Path
import sys

PIN="5f5cf9fae1ff4a885089f69b8222546250878ff7eebcd063dccb11405e624119"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def main(runtime,parent,reference,inputs,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo-misura.json"),PIN))
    config=json.loads(read(parent/"protocollo.json",policy["parentPolicySha256"]))
    prev=json.loads(read(reference,policy["heldSourceReportSha256"]))
    accepted={row["sourceId"]:row["priorPooled"] for row in prev["rows"] if row["agreesWithPrior"]}
    raw=read(parent/"sorgenti"/"gaia.csv",policy["catalogSha256"]).decode("ascii")
    gaia={row["source_id"]:row for row in csv.DictReader(StringIO(raw))}
    code=read(parent/"misura.py",policy["parentCodeSha256"])
    scope=dict(__file__=str(parent/"misura.py"),__name__="muse_core")
    exec(compile(code,scope["__file__"],"exec"),scope)
    step=policy["searchGridStepArcsec"]
    radius=round(policy["searchGridRadiusArcsec"]/step)
    grid=[round(i*step,3) for i in range(-radius,radius+1)]
    assert grid[-1]==policy["searchGridRadiusArcsec"]
    config["centroidGridArcsec"]=grid
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS
    from astropy import units as u

    catalog=SkyCoord([float(row["ra"]) for row in gaia.values()],
                     [float(row["dec"]) for row in gaia.values()],unit="deg")
    records=[]
    for path,(sid,product,digest) in zip(inputs,policy["independentPairs"],strict=True):
        assert sid in accepted and product!=prev["product"]
        with path.open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==digest
        with fits.open(path,memmap=True) as hdus:
            meta,data,var=hdus[0].header,hdus["DATA"],hdus["STAT"]
            header=data.header
            assert meta["ARCFILE"]==product+".fits" and meta["INSTRUME"]=="MUSE"
            assert data.shape==var.shape and header["CTYPE3"]=="AWAV"
            projection=WCS(header).celestial
            scales=np.linalg.svd(projection.pixel_scale_matrix,compute_uv=False)*3600
            assert scales[0]/scales[1]<1.01
            scale=float(np.sqrt(scales[0]*scales[1]))
            wave=header["CRVAL3"]+(np.arange(1,data.shape[0]+1)-header["CRPIX3"])*header["CD3_3"]
            bands={}
            sizes={}
            for name,(lo,hi) in zip(("blue","red","held"),policy["bandsAirAngstrom"],strict=True):
                select=(wave>=lo)&(wave<=hi)
                sizes[name]=int(select.sum())
                assert sizes[name]>=policy["minimumSpectralPlanesPerBand"]
                flux,variance=data.data[select],var.data[select]
                good=np.isfinite(flux).all(axis=0)&np.isfinite(variance).all(axis=0)&(variance>0).all(axis=0)
                bands[name]=(np.mean(np.where(np.isfinite(flux),flux,0),axis=0,dtype=np.float64),good)
            source=gaia[sid]
            years=(meta["MJD-OBS"]-(2457388.5-2400000.5))/365.25
            assert float(source["ref_epoch"])==2016.
            anchor=SkyCoord(float(source["ra"]),float(source["dec"]),unit="deg").spherical_offsets_by(
                float(source["pmra"])*years*u.mas,float(source["pmdec"])*years*u.mas)
            def profiles(sky):
                point=projection.world_to_pixel(sky)
                return {name:scope["measure"](np,image,valid,point,scale,config)
                        for name,(image,valid) in bands.items()}
            rows=profiles(anchor)
            stable=scope["stable"](rows,config)
            controls=[]
            for offset in config["controlOffsetsEastArcsec"]:
                blank=anchor.spherical_offsets_by(offset*u.arcsec,0*u.arcsec)
                if np.any(blank.separation(catalog).arcsec<=config["fittingRadiusArcsec"]):
                    controls.append(dict(offsetEastArcsec=offset,status="REJECT_CATALOGUE_SOURCE"))
                    continue
                control=profiles(blank)
                controls.append(dict(offsetEastArcsec=offset,profiles=control,passes=scope["stable"](control,config)))
            earlier=accepted[sid]["gaussianFwhmArcsec"]
            consistent=stable and abs(rows["held"]["gaussianFwhmArcsec"]-earlier)<=config["sidebandWidthAgreementArcsec"]
            records.append(dict(sourceId=sid,product=product,observationDate=meta["DATE-OBS"],mjd=meta["MJD-OBS"],
                                earlierFwhmArcsec=earlier,planeCounts=sizes,profiles=rows,controls=controls,
                                newStableCore=stable,consistentStarCore=consistent))
    result=dict(schema="BKL046_M8_MUSE_INDEPENDENT_ANCHOR_TEST_V1",protocolSha256=PIN,comparisons=records,
                referenceProduct=prev["product"],relativePsfVerified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    runtime,parent,reference,first,second,output=map(Path,sys.argv[1:])
    main(runtime,parent,reference,(first,second),output)