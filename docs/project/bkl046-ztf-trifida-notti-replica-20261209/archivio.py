"""Freeze and measure an archived disjoint pair after the IRSA acquisition failure."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np


HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"BKL046-ZTF-Trifida-Fotometria-Centro-20261209"
HELPER = "a52b7aa3ca805bc3f6079ea034c056b4ed64181804556d568925e86f4df3cf5b"
ARCHIVE = "BKL046-ZTF-M20-Piano-Copertura-Completa-20261208"
PINS = {
    "acquisizione.json":"f322e533974308888bd78f22a70ab0a8e30ea8bf38cb6e95b4f98b866f38f646",
    "recupero.json":"538b2fba15d92d95f3f00be7f814f134917f1881cba61cf61ba1145951953a85",
    "recupero-2.json":"710dab837f564246ffe5c932804b2608d1fc586273e09d325cd4b609902166ae",
    "recupero-3.json":"c5e9cc21dc36350d88b95d561e18da59aa5066f2b2c8f647eb637baf87d1e6a5",
    "recupero-4.json":"32f7ec50d66e09889904b85dca83d3f222e53712d25318969243d775bbb832bd",
    "recupero-5.json":"94631c994810d616faaafaeee7772440d198b43f81ae8b5273658449a8c56ea0",
    "recupero-6.json":"56b8e460b7f00496b0aaadc8b1b9b6b0fb1d2a8bdfc42704a7ea4069a9a55c46",
    "recupero-7.json":"9a5c842099ba3010746b5f20ed7d975a283c42d94d57e13012db18cf654b2144",
    "recupero-8.json":"616aff532b2315b8bdf634010702f8ed4daf54810d456e8a9596684999502f23",
}
PREVIOUS_IDS = ("20250509371586","20250606328808")
HALFWIDTH = 250


def pin(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected bytes: {path.name}")
    return raw


def frozen_geometry(root):
    folder = root/ARCHIVE/"ingressi"
    rows = {}
    for manifest, digest in PINS.items():
        for row in json.loads(pin(folder/manifest,digest)):
            if row.get("sha256"):
                rows.setdefault(row["file"],[]).append(row["sha256"])
    centre = SkyCoord(270.675,-22.9716666667,unit="deg")
    corner_coords = SkyCoord(centre.ra.deg+np.array([-1,-1,1,1])*HALFWIDTH/(3600*np.cos(centre.dec.rad)),
                             centre.dec.deg+np.array([-1,1,-1,1])*HALFWIDTH/3600,unit="deg")
    visits = []
    for path in sorted(folder.glob("*_sciimg.fits")):
        stamp = path.name.split("_")[1]
        if stamp[:8] in {item[:8] for item in PREVIOUS_IDS}:
            continue
        masks = path.with_name(path.name.replace("_sciimg.fits","_mskimg.fits"))
        products = []
        borders = []
        for image in (path,masks):
            sha = sha256(image.read_bytes()).hexdigest()
            if sha not in rows[image.name]:
                raise ValueError(f"Physical FITS differs from acquisition: {image.name}")
            hdr = fits.getheader(image)
            x,y = WCS(hdr).celestial.world_to_pixel(corner_coords)
            borders.append(float(min(x.min(),y.min(),hdr["NAXIS1"]-1-x.max(),hdr["NAXIS2"]-1-y.max())))
            products.append([image.name,sha])
        if min(borders) >= 14:
            visits.append(dict(stamp=stamp,products=products,minBorderPixels=min(borders)))
    pairs = []
    for left in visits:
        for right in visits:
            separation = (datetime.strptime(right["stamp"][:8],"%Y%m%d")-
                          datetime.strptime(left["stamp"][:8],"%Y%m%d")).days
            if left["stamp"][:4]==right["stamp"][:4] and 14<=separation<=42:
                min_border = min(left["minBorderPixels"],right["minBorderPixels"])
                pairs.append((-min_border,abs(separation-28),left["stamp"],right["stamp"],left,right))
    if not pairs:
        raise ValueError("No archived pair covers the fixed central footprint")
    *_,left,right = min(pairs)
    return dict(schema="BKL046_ZTF_TRIFID_ARCHIVE_FALLBACK_GEOMETRY_V1",halfWidthArcsec=HALFWIDTH,
                geometryEligibleVisits=len(visits),sameYearEligiblePairs=len(pairs),selected=[left,right],
                rule="Largest minimum four-corner FITS and mask margin, then nearest 28 days, then file IDs",
                minBorderPixels=14,readPhotometryForSelection=False)


def measure(root, frozen):
    if frozen != frozen_geometry(root):
        raise ValueError("Geometry selection changed")
    pin(OLD/"verifica.py",HELPER)
    api = runpy.run_path(str(OLD/"verifica.py"))
    centre = SkyCoord(*api["CENTRE"],unit="deg")
    previous = [api["epoch"](root,scene,centre)[0] for scene in api["SCENES"]]
    archived = [api["epoch"](root,(ARCHIVE+"/ingressi",*row["products"][0],*row["products"][1]),centre)[0]
                for row in frozen["selected"]]
    engine_dir = root/"BKL046-MARS-ZTF-notti-indipendenti-20261206"
    engine = runpy.run_path(str(api["pin"](engine_dir/"misura-coppie.py",
        "75e79687302283d579180bdedb930390640b411573480cb69c71461cea9bc78d")))
    code = engine["PINS"]
    core = runpy.run_path(str(api["pin"](root/"BKL046-MARS-ZTF-epoche-controllo-20261206"/"misura-ripetibilita.py",
        "e548a2d7d58295c5bf02068a7a38c5b3349bdaf19d2f116585d61aa088a71aaf")))
    aperture = runpy.run_path(str(api["pin"](root/"BKL046-MARS-ZTF-epoche-riproduzione-pubblica-20261206"/"aperture.py",
        "e3ca695769f26ec0a0fc5571611a52537a2c5497e34052d1b418dee2be02ecc9")))
    moment = runpy.run_path(str(api["pin"](root/"BKL046-MARS-ZTF-momenti-stellari-20261206"/"misura-momenti.py",
        code["misura-momenti.py"])))
    shape = runpy.run_path(str(api["pin"](root/"BKL046-MARS-ZTF-kernel-empirico-20261206"/"collauda-flusso.py",
        code["collauda-flusso.py"])))
    wcs = previous[0][2]
    base = api["roster"](root,wcs)
    selection = []
    for row in base:
        ra,dec = wcs.pixel_to_world_values(*row["peak"])
        x = (ra-centre.ra.deg)*3600*np.cos(centre.dec.rad)
        y = (dec-centre.dec.deg)*3600
        if max(abs(x),abs(y)) < HALFWIDTH:
            selection.append(dict(row,sector=[int((v+HALFWIDTH)//125) for v in (x,y)]))
    rows = []
    for ids, (left,right) in [(list(PREVIOUS_IDS),previous),([row["stamp"] for row in frozen["selected"]],archived)]:
        result = engine["measure_pair"](ids,left,right,selection,wcs,core,aperture,moment,shape)
        result.pop("empiricalMoments",None)
        rows.append(result)
    return dict(schema="BKL046_ZTF_TRIFID_INDEPENDENT_NIGHT_ARCHIVE_CHECK_V1",sameFixedRoster=True,
                retainedGaiaStars=len(selection),sameCCDWithinPair=True,ccdDiffersBetweenPairs=True,
                comparisonDomainHalfWidthArcsec=HALFWIDTH,sectorSizeArcsec=125,pairs=rows,
                nativeExecutions=0,scientificClosure=False)


if __name__ == "__main__":
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    mode, raw_root = sys.argv[1:3]
    root = Path(raw_root)
    if mode == "freeze":
        result = frozen_geometry(root)
    elif mode == "measure":
        result = measure(root,json.loads(Path(sys.argv[3]).read_bytes()))
    else:
        raise ValueError("Select freeze or measure")
    print(json.dumps(result,sort_keys=True,allow_nan=False))
