"""Project valid N662 and continuum-subtracted Hα products on the same STIS axes."""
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
    "supporto.json": "ecd294a2950add5cb58a3b51eb8cb5f98b9369f4b546dcb1a85d68454e6c5a62",
    "griglia-estesa.json": "8534c07fdc9562111e345ca3642b245dc1904654b8e2a76c7169e446b612f19a",
    "gridEngine": "17d0dfe37ce223c632bc664786640ad27b3427c18606ab98fd431f50388daec6",
    "projectionEngine": "4862f1905c0f169ad0528cd994bec3767a9c53dc9e39a32f8f4ec62bd80b48e9",
    "bilinear": "544f6f935f75ea7550ca40225307fee174fd4c223b1686d7c4f7feaf2d31b0ef",
}


def pinned(path,name=None,digest=None,size=None):
    raw=path.read_bytes()
    assert (size is None or size==len(raw)) and sha256(raw).hexdigest()==(digest or PINS[name or path.name]),path
    return raw


def import_reference(path, tag):
    pinned(path,tag)
    return runpy.run_path(str(path))


def main(root,output):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    here=Path(__file__).parent
    inv=json.loads(pinned(here/"acquisizione.json"))
    stis=json.loads(pinned(here/"profili-stis.json"))
    support=json.loads(pinned(here/"supporto.json"))
    prior=json.loads(pinned(here/"griglia-estesa.json"))
    measured={(r["target"],r["tile"],r["halfProjectionWidthArcsec"],tuple(r["backgroundRingArcsec"]),r["stisFile"]):
              next(f for f in r["expandedGrid"] if f["fitRadiusArcsec"]==1.4) for r in prior["rows"]}
    observed={r["file"]:r["allFiniteAndNonconstant"] for r in support["rows"]}
    spectra={r["target"]:r["profiles"] for r in stis["targets"]}
    grid=import_reference(here/"estendi-griglia.py","gridEngine")
    model=import_reference(root/"BKL046-SMP27-proiezione-STIS-DeMCELS-20261205"/"verifica.py","projectionEngine")
    interp=import_reference(root/"BKL046-SMP27-DeMCELS-larghezze-core-20261205"/"verifica.py","bilinear")
    samples=np.linspace(-3.1,3.1,125)
    widths=np.arange(19,302,2)
    shifts=np.arange(-240,241)
    rows=[]
    for obj in inv["report"]:
        name=obj["target"]
        profiles=spectra[name]
        angle=profiles[0]["angle"]
        coord=SkyCoord(*obj["hstTargetJ2000"],unit=("hourangle","deg"))
        banks=[grid["scan_model"](p,samples,widths,shifts) for p in profiles]
        for tile,products in sorted(obj["demcelsTiles"].items()):
            for p in products:
                path=here/"fits"/name/p["file"]
                kind=p["file"].split(".dr01.fits")[0].split(tile+".")[1]
                identity=dict(target=name,tile=tile,product=kind,sha256=p["sha256"])
                if not observed[path.name]:
                    rows.append(identity|dict(status="NO_CORE_PIXEL_SUPPORT",fits=[]))
                    continue
                with fits.open(io.BytesIO(pinned(path,digest=p["sha256"],size=p["bytes"]))) as ff:
                    image=ff[0].data.astype(float)
                    wcs=WCS(ff[0].header).celestial
                    vv={}
                    for half in (2.,3.):
                        for ring in ((3.,5.),(4.,6.)):
                            x,y=model["project"](image,wcs,coord,angle,half,ring,interp["bilinear"])
                            assert np.array_equal(x,samples)
                            for profile,bank in zip(profiles,banks,strict=True):
                                val=grid["fit"](x,y,bank,widths,shifts,1.4)
                                key=(name,tile,half,ring,profile["file"])
                                if kind=="ha_sub_r":
                                    assert val=={k:v for k,v in measured[key].items() if k!="fitRadiusArcsec"}
                                vv[(half,ring,profile["file"])]=val
                fits_rows=[dict(halfProjectionWidthArcsec=half,backgroundRingArcsec=ring,stisFile=file)|value
                           for (half,ring,file),value in vv.items()]
                rows.append(identity|dict(status="MEASURED",fits=fits_rows))
    assert len(rows)==18 and sum(r["status"]=="MEASURED" for r in rows)==14
    out=dict(schema="BKL046_DEMCELS_N662_HALPHA_PROFILE_COMPARISON_V1",pins=PINS,
             contributionsOfExposureAndFilterAndSubtractionSeparated=False,
             absolutePsfQualified=False,scientificClosuresAdded=0,rows=rows)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(out,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
