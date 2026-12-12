"""Compare ZTF pipeline PSF photometry for roster stars in the four fixed M20 exposures."""
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.io.fits import getheader, open as fits_open
import astropy.units as u
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np

PINS={
    "acquisizione.json":"cf7ae8ea442742ca8c2141fb8322bb571c443ba85dc0aea4958444ed812227f1",
    "stelle.json":"64d92648664782380b8f6808d0218b9790baedd604b8df81068a92f5d9633eef",
    "oldReferenceScience":"6c973edcb379e678d7812fcb60841ea1bb4db4f1af96840d95b7d60e85bc403f",
    "oldApertureResults":"279331b0f3d271ad9eb5a8d2ec51d94fc10eeffb9c653868155792d621fd66a5",
    "guardResults":"7321a65014d7305ccb6fdd301f33788dbcfe2cbc48e443b2ed003eded630c9c3",
}
CLEAN=0xffff^2050


def pinned(path,digest):
    assert sha256(path.read_bytes()).hexdigest()==digest,path
    return path


def catalog(record,folder,sky,stars):
    with fits_open(pinned(folder/record["file"],record["sha256"]),memmap=False) as data:
        assert data[0].header["INFOBITS"]==0 and data[0].header["PCOLOR"]=="g-R"
        zp=float(data[0].header["MAGZP"])
        table=data["PSF_CATALOG"].data
        assert len(table)==record["tables"][0]["rows"]
        valid=np.isfinite(table["ra"]) & np.isfinite(table["dec"])
        subselection=table[valid]
        positions=SkyCoord(subselection["ra"],subselection["dec"],unit="deg")
        near,dist,_=sky.match_to_catalog_sky(positions)
        _,second,_=sky.match_to_catalog_sky(positions,nthneighbor=2)
        possible=(dist.arcsec<=1.4) & (second.arcsec>=2.0)
        rows={}
        reasons=Counter()
        repeated=Counter(near[possible])
        for item,idx,ok,error in zip(stars,near,possible,dist.arcsec,strict=True):
            if not ok or repeated[idx]!=1:
                reasons["no_unique_astrometric_match"]+=1
                continue
            row=subselection[idx]
            mask=int(row["flags"])
            if mask<0 or mask&CLEAN:
                reasons["catalogue_quality_flag"]+=1
                continue
            if (not all(np.isfinite(row[k]) for k in ("flux","sigflux","mag","snr","chi"))
                    or row["flux"]<=0 or row["sigflux"]<=0 or row["snr"]<20 or not 0<row["chi"]<=2):
                reasons["photometric_quality"]+=1
                continue
            assert abs(float(row["mag"])+2.5*np.log10(float(row["flux"]))) < .002
            rows[item["gaiaSource"]]={
                "id":int(row["sourceid"]),"flux":float(row["flux"]),"instrumentalMagnitude":float(row["mag"]),
                "snr":float(row["snr"]),"flag":mask,"matchArcsec":float(error),
            }
        assert len(rows)+sum(reasons.values())==len(stars)
        return rows,reasons,zp


def summarize(delta):
    a=np.asarray(delta)
    return dict(n=len(a),median=float(np.median(a)),p90Abs=float(np.percentile(abs(a),90)))


def analyze(ids,prior,guarded,table,stars,drops):
    one,two=[table[id_][0] for id_ in ids]
    known={r["id"] for r in prior["empiricalMoments"]["stars"]}
    tested={r["id"] for f in guarded["comparison"]["folds"] for r in f["test"]}
    assert tested<=known
    zp=[table[id_][2] for id_ in ids]
    rows=[]
    for r in stars:
        key=r["gaiaSource"]
        if key not in one or key not in two:
            continue
        a,b=one[key],two[key]
        instrumental=b["instrumentalMagnitude"]-a["instrumentalMagnitude"]
        rows.append(dict(gaiaSource=key,sector=r["sector"],entries=[a,b],
                         rawDifferenceMag=instrumental,zeropointDifferenceMag=instrumental+zp[1]-zp[0],
                         inApertureBaseline=key in known,inBothImageGuardedControls=key in tested))
    summary={}
    groups = {
        "all": rows,
        "apertureOutsideGuarded": [r for r in rows if r["inApertureBaseline"] and not r["inBothImageGuardedControls"]],
        "withinGuarded": [r for r in rows if r["inBothImageGuardedControls"]],
    }
    for cohort,chosen in groups.items():
        controls=[]
        for g in (0,1):
            train=[r["rawDifferenceMag"] for r in chosen if sum(r["sector"])%2==g]
            test=[r for r in chosen if sum(r["sector"])%2!=g]
            if min(len(train),len(test))<5:
                continue
            correction=float(np.median(train))
            controls.append(dict(trainingGroup=g,ntrain=len(train),ntest=len(test),
                zeropointOnly=summarize([r["zeropointDifferenceMag"] for r in test]),
                fittedScalar=summarize([r["rawDifferenceMag"]-correction for r in test])))
        summary[cohort]=dict(stars=len(chosen),folds=controls)
    return dict(exposures=ids,pairedCatalogStars=len(rows),apertureBaselineOverlap=sum(r["inApertureBaseline"] for r in rows),
                bothImageGuardedOverlap=sum(r["inBothImageGuardedControls"] for r in rows), fitsMagZp=zp,
                singleCatalogRejections=[dict(drops[id_]) for id_ in ids], summary=summary,rows=rows)


def main(root,folder,output):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    evidence=json.loads(pinned(folder/"acquisizione.json",PINS["acquisizione.json"]).read_bytes())
    assert len(evidence["inputs"])==4 and len({r["sha256"] for r in evidence["inputs"]})==4
    replay=root/"BKL046-MARS-ZTF-epoche-riproduzione-pubblica-20261206"
    old=pinned(replay/"scaricati-irsa"/"BKL046-MARS-ZTF-coppia-continua-v1-input"/"M20-sci.fits",PINS["oldReferenceScience"])
    stars=json.loads(pinned(replay/"stelle.json",PINS["stelle.json"]).read_bytes())["fields"]["M20"]
    xy=np.array([r["peak"] for r in stars])
    sky=WCS(getheader(old)).celestial.pixel_to_world(xy[:,0],xy[:,1])
    prior=json.loads(pinned(root/"BKL046-MARS-ZTF-M20-copertura-1800-20261206"/"riscontro.json",PINS["oldApertureResults"]).read_bytes())
    guard=json.loads(pinned(root/"BKL046-MARS-ZTF-M20-kernel-esteso-20261206"/"riscontro.json",PINS["guardResults"]).read_bytes())
    table={}
    for item in evidence["inputs"]:
        table[item["exposure"]]=catalog(item,folder,sky,stars)
    drops={k:v[1] for k,v in table.items()}
    result=[]
    for oldpair,guardpair in zip(prior["pairs"],guard["pairs"],strict=True):
        assert oldpair["referenceIds"]==guardpair["referenceIds"]
        result.append(analyze(oldpair["referenceIds"],oldpair["wideFootprint"],guardpair["wideFootprint"],table,stars,drops))
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL046_M20_ZTF_PSF_CATALOG_CONTROL_V1","sourcePins":PINS,
                   "matchArcsec":1.4,"secondNearestMinimumArcsec":2,"minimumSnr":20,
                   "sharedImagesWithApertureTests":True,"usedOnlyOldWcsNotOldPixels":True,
                   "colourTermApplied":False,"nativePixInsightExecution":False,"pairs":result},
                  f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
