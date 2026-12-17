"""Compare the differential STIS-to-DeMCELS smoothing across distinct nebulae."""
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np


PINS = {
    "acquisizione.json": "929ab818dd6fa0eeab43831cc5c7dcdcf3327250f9412d02ea156547da9efe45",
    "profili-stis.json": "192e9da2a7fdc15069ee8b684ce230c56b6f166aae9b1c09d8dabc68825651a0",
    "geometry": "4862f1905c0f169ad0528cd994bec3767a9c53dc9e39a32f8f4ec62bd80b48e9",
    "interpolator": "544f6f935f75ea7550ca40225307fee174fd4c223b1686d7c4f7feaf2d31b0ef",
    "smp27Fit": "b606373263027b9e57ec2983884dd75a41c797c52da37e6331b37052bbaa779f",
}


def pinned(path,name=None,digest=None,size=None):
    raw=path.read_bytes()
    assert (size is None or size==len(raw)) and sha256(raw).hexdigest()==(digest or PINS[name or path.name]),path
    return raw


def import_reference(path, tag):
    pinned(path,tag)
    return runpy.run_path(str(path))


def reference_model(target):
    return [dict(file=row["file"],extver=1,crossDispersionArcsecPerPixel=row["arcsecPerRow"],
        windows=[dict(detectorRows=w["rows"],peakRow=w["shape"]["peakRow"],
                      countsPerDetectorRow=w["countsPerSecondPerRow"]) for w in row["windows"]])
        for row in target["profiles"]]


def selection(function, x, y, model):
    try:
        return dict(status="FIT", **function(x, y, model))
    except ValueError as exc:
        if str(exc) != "No positive profile fit":
            raise
        return dict(status="NO_POSITIVE_PROFILE_FIT", stisFile=model[0], extver=model[1])


def main(root,output):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    here=Path(__file__).parent
    inv=json.loads(pinned(here/"acquisizione.json"))
    stis=json.loads(pinned(here/"profili-stis.json"))
    assert stis["acquisitionSha256"]==PINS["acquisizione.json"]
    repro=root/"BKL046-SMP27-proiezione-STIS-DeMCELS-20261205"
    engine=import_reference(repro/"verifica.py","geometry")
    interp=import_reference(root/"BKL046-SMP27-DeMCELS-larghezze-core-20261205"/"verifica.py","interpolator")
    smp27=json.loads(pinned(repro/"riscontro.json","smp27Fit"))
    t16={v["gaussianKernelFwhmArcsec"] for r in smp27["rows"] if r["tile"]=="LMC_c35_T16"
         for v in r["fits"] if not v["optimumAtGridBoundary"]}
    assert t16=={1.08}
    positions={v["target"]:v for v in stis["targets"]}
    rows=[]
    for obj in inv["report"]:
        label=obj["target"]
        coords=SkyCoord(*obj["hstTargetJ2000"],unit=("hourangle","deg"))
        shape=positions[label]
        angle=shape["profiles"][0]["angle"]
        models=engine["templates"](reference_model(shape),np.linspace(-3.1,3.1,125))
        for tile,products in sorted(obj["demcelsTiles"].items()):
            product,=[v for v in products if ".ha_sub_r." in v["file"]]
            path=here/"fits"/label/product["file"]
            with fits.open(io.BytesIO(pinned(path,digest=product["sha256"],size=product["bytes"]))) as ff:
                data=ff[0].data.astype(float)
                wcs=WCS(ff[0].header).celestial
                for half in (2.,3.):
                    for ring in ((3.,5.),(4.,6.)):
                        x,y=engine["project"](data,wcs,coords,angle,half,ring,interp["bilinear"])
                        fitted=[selection(engine["selection"],x,y,v) for v in models]
                        inherited=[]
                        if tile=="LMC_c35_T16":
                            for file,ext,width,shift,grid in models:
                                constrained=width==1.08
                                assert np.any(constrained)
                                fixed=selection(engine["selection"],x,y,(file,ext,width[constrained],shift[constrained],grid[constrained]))
                                fixed["gaussianWidthFixed"]=True
                                fixed["optimumAtGridBoundary"]=(abs(fixed["centroidShiftArcsec"])==1.2 if fixed["status"]=="FIT" else None)
                                inherited.append(fixed)
                        rows.append(dict(target=label,tile=tile,positionAngleEastOfNorthDeg=angle,
                                         halfProjectionWidthArcsec=half,backgroundRingArcsec=ring,
                                         positionArcsec=x.tolist(),deMcelsProfile=y.tolist(),localFits=fitted,
                                         fixedKernelFromSmp27Fits=inherited))
    report=dict(schema="BKL046_STIS_DEMCELS_INDEPENDENT_NEBULAE_DIFFERENTIAL_FIT_V1",
                evidenceSha256=PINS,nucleusRadiusArcsec=1.4,wingsArcsec=[1.6,2.3],
                absolutePsfQualified=False,scientificClosuresAdded=0,rows=rows)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
