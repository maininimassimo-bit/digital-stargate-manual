from csv import DictReader
from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS

TARGET="895e8de4205e0fef17169a02d806494a770008f81b6bd631a5f482d4d627cb79"
RUNNER="e8a1ccf1597a9e62c1db95b3c7d1fa49a38db75ac8d08844220afdaE0f93f15b".lower()
RESIDUAL="5d4968ddb4cbe959cb3f1f00f7b05276fcb57bc03cc1413ea205d05ccf292313"
DECAM_PLAN="88730145888136d74efac59c90e12468c553206b274222677a1b426c43ed9e5c"
CSV="d4033c40d659ef50deaac6d20c2109832a09d998acafc2662fe9403074b09d55"
REFERENCE_COORDINATES=(270.675,-22.971666666666668)


def checked(path,pin):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==pin,path


def footprint(path,sky):
    header=fits.getheader(path)
    wcs=WCS(header,naxis=2).celestial
    x,y=wcs.world_to_pixel(sky)
    width,height=header["NAXIS1"],header["NAXIS2"]
    inside=np.isfinite(x)&np.isfinite(y)&(x>=-.5)&(y>=-.5)&(x<=width-.5)&(y<=height-.5)
    return wcs,width,height,inside


def main(work,old,prior,decam,target,output):
    assert output.parent==work
    checked(target,TARGET)
    position=SkyCoord(*REFERENCE_COORDINATES,unit="deg").icrs
    wcs,w,h,one=footprint(target,SkyCoord([position]))
    center=wcs.pixel_to_world((w-1)/2,(h-1)/2).icrs
    where=wcs.world_to_pixel(position)
    assert not one[0]

    residual={}
    def capture(margin,sky,lost):
        subset=sky[lost].icrs
        residual[margin]=subset

    driver=prior/"ridondanza-scienza.py"
    checked(driver,RUNNER)
    previous=prior/"ridondanza-scienza-riscontro.json"
    checked(previous,RESIDUAL)
    src=driver.read_text(encoding="utf-8")
    needle="        reports[str(margin)]=dict("
    assert src.count(needle)==1
    src=src.replace(needle,"        capture(margin,sky,~next_measured)\n"+needle)
    env=dict(__file__=str(driver),__name__="frozen_residual",capture=capture)
    exec(compile(src,str(driver),"exec"),env)
    with tempfile.TemporaryDirectory(dir=work) as folder:
        replica=Path(folder)/"replay.json"
        env["main"](prior,old,target,replica)
        assert replica.read_bytes()==previous.read_bytes()
    assert {key:sky.size for key,sky in residual.items()}=={0:22,64:25}

    checked(decam/"protocollo.json",DECAM_PLAN)
    plan=json.loads((decam/"protocollo.json").read_bytes())
    views=[]
    for item in plan["inputs"]:
        if item["fullRoot"]!="new":
            continue
        path=decam/item["full"]
        checked(path,item["fullSha256"])
        dw,nx,ny,ref=footprint(path,SkyCoord([position]))
        assert ref[0]
        counts={}
        for margin,sky in residual.items():
            _,_,_,covered=footprint(path,sky)
            counts[str(margin)]=int(covered.sum())
        views.append(dict(file=item["full"],sha256=item["fullSha256"],centerIncluded=True,coveredZtfResiduals=counts))
    assert len(views)==3

    rows=[]
    csv_path=work/"ztf-candidati.csv"
    checked(csv_path,CSV)
    with csv_path.open("r",encoding="ascii",newline="") as stream:
        for record in DictReader(stream):
            assert record["filtercode"]=="zr" and int(record["infobits"])==0
            corners=SkyCoord([float(record[f"ra{i}"]) for i in range(1,5)],
                             [float(record[f"dec{i}"]) for i in range(1,5)],unit="deg").icrs
            vec=corners.cartesian.xyz.value.T
            normals=np.cross(vec,np.roll(vec,-1,axis=0))
            normals/=np.linalg.norm(normals,axis=1)[:,None]
            signs=normals@vec.sum(axis=0)
            normals*=np.sign(signs)[:,None]
            margin_deg=float(np.rad2deg(np.arcsin(np.min(normals@position.cartesian.xyz.value))))
            assert margin_deg>0
            rows.append(dict(filefracday=record["filefracday"],field=int(record["field"]),
                             ccd=int(record["ccdid"]),quadrant=int(record["qid"]),marginDeg=margin_deg,
                             centerRa=float(record["ra"]),centerDec=float(record["dec"])))
    assert len(rows)==62
    rows.sort(key=lambda row:(-row["marginDeg"],row["filefracday"],row["field"],row["ccd"],row["quadrant"]))
    best={}
    for row in rows:
        day=row["filefracday"][:8]
        if day not in best:
            best[day]=row
        if len(best)==3:
            break

    report=dict(schema="BKL046_M20_ZTF_FIELD_IDENTITY_CONTROL_V1",
                catalog="SIMBAD M20 ICRS", catalogRaDecDeg=REFERENCE_COORDINATES,
                currentTargetSha256=TARGET,currentTargetDimensions=[w,h],
                currentTargetCenterDeg=[float(center.ra.deg),float(center.dec.deg)],
                centerDistanceDeg=float(position.separation(center).deg),
                catalogPositionPixel=[float(x) for x in where],catalogPositionInside=False,
                residualReplayByteExact=True,decamViews=views,irsaMetadataCount=len(rows),
                candidateCatalogPositionInsideOnly=True,topIndependentNights=list(best.values()),
                nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
