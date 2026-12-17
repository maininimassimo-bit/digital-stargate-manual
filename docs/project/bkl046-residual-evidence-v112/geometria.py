"""Reconstruct the exact partner CCD of each sealed stellar aperture from WCS."""
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
import json
from math import exp, log
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,sys.argv.pop(1))
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np

INPUTS = {
    "misure.json":"0eb1d415577e6813ffc49be7e6a2df41ce6fe12708536364fa7c2e18edcae1f8",
    "acquisizione.json":"aeea944575f3d0bfdce84747b96079c599995775d013d79f1fbaac3ca1ffe4cc",
    "coorte.json":"3f055e58aadc710e6749b236d0adb90ab905b18d0c15f64aec4e09ef664bc308",
    "riepilogo.json":"700917cc4c1b70d4e17402b00c8fbf961104d4fc93b10b9daeabd167a5e10a19",
}


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    if digest(raw)!=pin:
        raise ValueError(f"Unexpected SHA256 for {path.name}")
    return raw


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes()==raw
    return digest(raw)


def load_frame(root,row):
    file=root/"frames"/row["file"]
    assert len(read(file,row["sha256"]))==row["bytes"]
    with fits.open(file,memmap=True,lazy_load_hdus=True) as items:
        header=items[1].header
        assert (header["RUN"],header["IMAGEID"])==(row["run"],row["ccd"])
        return dict(wcs=WCS(header,naxis=2),height=header["NAXIS2"],width=header["NAXIS1"],
                    ccd=row["ccd"],date=datetime.fromisoformat(header["DATE-OBS"]))


def locate(row,reference,partners):
    dy,dx=np.mgrid[-12:13,-12:13]
    x,y=row["x"],row["y"]
    ref=reference[row["ccd"]]
    sky=ref["wcs"].pixel_to_world(x+dx,y+dy)
    matches=[]
    for peer in partners.values():
        u,v=peer["wcs"].world_to_pixel(sky)
        if (np.isfinite(u+v)&(u>=0)&(v>=0)&(u<peer["width"]-1)&(v<peer["height"]-1)).all():
            matches.append((peer,float(u[12,12]),float(v[12,12])))
    if len(matches)!=1:
        raise ValueError("Accepted aperture has no unique geometry replay")
    peer,u,v=matches[0]
    return dict(row,partnerCCD=peer["ccd"],partnerX=u,partnerY=v,
                refYFraction=y/ref["height"],partnerYFraction=v/peer["height"])


def group(rows):
    if not rows:
        return dict(stars=0,medianLogResidual=None)
    return dict(stars=len(rows),medianLogResidual=median(row["logResidual"] for row in rows))


def report_pair(rows):
    train=[row for row in rows if 2 not in (row["ccd"],row["partnerCCD"])]
    ref_ccds=set(row["ccd"] for row in train)
    peer_ccds=set(row["partnerCCD"] for row in train)
    if len(train)<12 or min(len(ref_ccds),len(peer_ccds))<2:
        raise ValueError("Insufficient non-CCD2 training under frozen diagnostic")
    center=median(log(row["fluxA"]/row["fluxB"]) for row in train)
    for row in rows:
        row["logResidual"]=log(row["fluxA"]/row["fluxB"])-center
    cells=defaultdict(list)
    for row in rows:
        cells[(row["ccd"],row["partnerCCD"])].append(row)
    masks={
        "ref2Only": lambda row: row["ccd"]==2 and row["partnerCCD"]!=2,
        "partner2Only": lambda row: row["ccd"]!=2 and row["partnerCCD"]==2,
        "both2": lambda row: row["ccd"]==2 and row["partnerCCD"]==2,
        "neither2": lambda row: 2 not in (row["ccd"],row["partnerCCD"]),
    }
    groups={key:[r for r in rows if check(r)] for key,check in masks.items()}
    assert sum(map(len,groups.values()))==len(rows)
    strata=[]
    for key,selected in groups.items():
        for coordinate in ("refYFraction","partnerYFraction"):
            for band in range(4):
                strata.append(dict(role=key,coordinate=coordinate,band=band,**group(
                    [r for r in selected if band/4<=r[coordinate]<(band+1)/4])))
    return dict(commonScaleBFit=exp(center),trainingStars=len(train),trainingReferenceCCDs=sorted(ref_ccds),
                trainingPartnerCCDs=sorted(peer_ccds),roles={k:group(v) for k,v in groups.items()},
                transitions=[dict(refCCD=a,partnerCCD=b,**group(v)) for (a,b),v in sorted(cells.items())],
                focalYStrata=strata)


def main(root,previous,survey):
    data=json.loads(read(previous/"misure.json",INPUTS["misure.json"]))
    results=json.loads(read(previous/"riepilogo.json",INPUTS["riepilogo.json"]))
    cohort=json.loads(read(survey/"coorte.json",INPUTS["coorte.json"]))
    acq=json.loads(read(survey/"acquisizione.json",INPUTS["acquisizione.json"]))
    assert acq["cohortSha256"]==INPUTS["coorte.json"] and results["detailsSha256"]==INPUTS["misure.json"]
    assert results["directionalReplication"] and len(data)==8
    report=[]
    detail={}
    for field in cohort["fields"]:
        name=field["family"]
        a,b=field["runs"]
        left,right=({row["ccd"]:load_frame(survey,row) for row in acq["frames"] if row["run"]==run}
                    for run in (a,b))
        assert set(left)==set(right)=={1,2,3,4}
        lag=(min(row["date"] for row in right.values())-max(row["date"] for row in left.values())).total_seconds()
        rows=[locate(row,left,right) for row in data[name]["scored"]]
        detail[name]=rows
        report.append(dict(field=name,night=field["night"],runs=[a,b],minimumBMinusASeconds=lag,**report_pair(rows)))
    assert sum(len(rows) for rows in detail.values())==1306
    output_pin=save(root/"geometria.json",detail)
    totals={key:sum(field["roles"][key]["stars"] for field in report) for key in report[0]["roles"]}
    assert sum(totals.values())==1306
    summary=dict(schema="BKL046_IGAPS_CCD2_GEOMETRY_EXPLORATORY_V1",inputs=INPUTS,detailsSha256=output_pin,
                 fields=report,roleTotals=totals,allReferencePosesEarlier=all(
                     f["minimumBMinusASeconds"]>0 for f in report),referencePoseOrderIdentifiable=False,
                 usesNewPixelArrays=False,scientificClosure=False,pixInsightStarted=False)
    print(save(root/"riepilogo.json",summary),totals)
    for field in report:
        print(field["field"],field["minimumBMinusASeconds"],field["roles"])


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
