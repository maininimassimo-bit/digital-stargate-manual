"""Audit the old field label and evaluate stellar photometry at the catalogued Trifid centre."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys
import warnings
from zipfile import ZipFile

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np
from scipy.spatial import cKDTree


IDENTITY = "BKL046-M20-ZTF-Verifica-Identita-Celeste-20261209"
EPOCHS = "BKL046-M20-ZTF-Epoche-Indipendenti-20261209"
WIDE = "BKL046-MARS-ZTF-M20-copertura-1800-20261206"
CENTRE = (270.675, -22.971666666666668)
SCENES = (
    (IDENTITY, "1800-20250509-sci-retry.fits", "22f422163394bfe0241401211c9a53d873c148ff92299de1fe5b261db6671d33",
     "1800-ztf_20250509371586_001324_zr_c03_o_q1_mskimg.fits", "41542eb64f1da0d183b3541c3370667b2de8a84a919559f12157c42f027b2099"),
    (EPOCHS, "retry-1200-20250606-sci.fits", "04e1ff223af3519567e1bdbd6ba029c2845c858289b8d21f29681c2a25150f92",
     "1100-ztf_20250606328808_001324_zr_c03_o_q1_mskimg.fits", "a09092b38b4ab1c2d5923c970cccbdd9890c5fc61d16f43179dd0db4d271d992"),
)


def pin(file, expected):
    if sha256(file.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Frozen input differs: {file.name}")
    return file


def inside(wcs, shape, coord):
    x,y = wcs.world_to_pixel(coord)
    return bool(0 <= x < shape[1]-1 and 0 <= y < shape[0]-1)


def epoch(root, scene, centre):
    folder, photo, photo_pin, mask, mask_pin = scene
    a, hdr = fits.getdata(pin(root/folder/photo,photo_pin),header=True)
    b, mh = fits.getdata(pin(root/folder/mask,mask_pin),header=True)
    wcs = WCS(hdr).celestial
    masked_wcs = WCS(mh).celestial
    if hdr["FILENAME"] != mh["FILENAME"] or hdr["OBSJD"] != mh["OBSJD"] or hdr["INFOBITS"] != 0:
        raise ValueError("Science image and mask refer to different visits")
    if not inside(wcs,a.shape,centre) or not inside(masked_wcs,b.shape,centre) or hdr.comments["SEEING"].casefold()!="seeing fwhm [pixels]":
        raise ValueError("Expected centre or seeing unit differs")
    corners = np.array([[0,0],[a.shape[1]-1,0],[0,a.shape[0]-1],[a.shape[1]-1,a.shape[0]-1],
                        [a.shape[1]//2,a.shape[0]//2]])
    positions = masked_wcs.all_world2pix(wcs.all_pix2world(corners,0),0)
    dx,dy = np.rint(positions[0]-corners[0]).astype(int)
    if np.max(np.abs(positions-corners-[dx,dy])) > 1e-6:
        raise ValueError("Mask is not an integer-aligned detector crop")
    x0,y0 = max(0,-dx),max(0,-dy)
    x1,y1 = min(a.shape[1],b.shape[1]-dx),min(a.shape[0],b.shape[0]-dy)
    dq = np.full(a.shape,65535,dtype=np.uint16)
    dq[y0:y1,x0:x1] = b[y0+dy:y1+dy,x0+dx:x1+dx].astype(np.uint16)
    return (a,dq,wcs,hdr), [int(dx),int(dy)]


def roster(root, wcs):
    leaf = root/"DSG-Shared-BKL046-M20-DECam-Gaia-registro-d5965b4af272"/"BKL046-M20-DECam-Gaia-registro-v1.zip"
    with ZipFile(pin(leaf,"d5965b4af272cfd04d9cffc1c79ce0eed26dacbd377bfba203ceefd99d3192dd")) as archive:
        raw = archive.read("catalog.csv")
    if sha256(raw).hexdigest() != "cd8dc97c2e478235c1ec0b9b642ac1f9e6e923e77a89282d6490b29db2d85b8d":
        raise ValueError("Gaia catalogue differs")
    rows = []
    for row in csv.DictReader(StringIO(raw.decode("utf-8-sig"))):
        ra,dec = float(row["ra"]),float(row["dec"])
        mag = float(row["phot_g_mean_mag"]) if row["phot_g_mean_mag"] else None
        # The nearest-neighbour check sees all catalogued neighbours including those outside the magnitude window.
        dt = 2025.4-float(row["ref_epoch"])
        dec += dt*float(row["pmdec"] or 0)/3600000
        ra += dt*float(row["pmra"] or 0)/(3600000*np.cos(np.deg2rad(dec)))
        x = (ra-CENTRE[0])*3600*np.cos(np.deg2rad(CENTRE[1]))
        y = (dec-CENTRE[1])*3600
        if max(abs(x),abs(y)) <= 460:
            rows.append((row["source_id"],ra,dec,mag,x,y))
    plane = np.asarray([(row[4],row[5]) for row in rows])
    distances,_ = cKDTree(plane).query(plane,k=2)
    result = []
    for row, nearest in zip(rows,distances[:,1],strict=True):
        ident,ra,dec,mag,x,y = row
        if max(abs(x),abs(y)) >= 450 or mag is None or not 14.5 <= mag <= 17.5 or nearest < 8:
            continue
        peak = wcs.world_to_pixel_values(ra,dec)
        result.append(dict(gaiaSource=ident, peak=[float(v) for v in peak],
                           sector=[int((x+450)//225),int((y+450)//225)]))
    if len({s["gaiaSource"] for s in result}) != len(result):
        raise ValueError("Duplicate Gaia identifier")
    return result


def main(root):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    centre = SkyCoord(*CENTRE,unit="deg")
    record = json.loads(pin(root/IDENTITY/"riscontro.json",
                            "e1495216f7e8c58b22e1e56c4cdaa71eb0b812e53d201b2353c95d1874401108").read_bytes())
    original = root/WIDE
    manifest = json.loads(pin(original/"acquisizioni-v2.json",
        "0c0a8fab0a56832bf4b4c2038607cf7d46686811216e9165c946957af2999a41").read_bytes())
    historical = []
    for member in manifest["inputs"]:
        if member["role"] != "science":
            continue
        hdr = fits.getheader(pin(original/"ritagli"/member["path"],member["sha256"]))
        included = inside(WCS(hdr).celestial,(hdr["NAXIS2"],hdr["NAXIS1"]),centre)
        if included:
            raise ValueError("Historical exposure unexpectedly contains catalogued M20")
        historical.append(member["referenceId"])
    if len(historical) != 4 or record["catalogPositionInside"] or tuple(record["catalogRaDecDeg"]) != CENTRE:
        raise ValueError("Unexpected identity audit")
    (left,off1),(right,off2) = [epoch(root,scene,centre) for scene in SCENES]
    if left[3]["FILENAME"] == right[3]["FILENAME"] or (left[3]["FIELDID"],right[3]["FIELDID"]) != (1324,1324):
        raise ValueError("Unexpected independent epoch identities")
    previous = root/"BKL046-MARS-ZTF-notti-indipendenti-20261206"
    engine = runpy.run_path(str(pin(previous/"misura-coppie.py",
        "75e79687302283d579180bdedb930390640b411573480cb69c71461cea9bc78d")))
    code = engine["PINS"]
    core = runpy.run_path(str(pin(root/"BKL046-MARS-ZTF-epoche-controllo-20261206"/"misura-ripetibilita.py",
        "e548a2d7d58295c5bf02068a7a38c5b3349bdaf19d2f116585d61aa088a71aaf")))
    aperture = runpy.run_path(str(pin(root/"BKL046-MARS-ZTF-epoche-riproduzione-pubblica-20261206"/"aperture.py",
        "e3ca695769f26ec0a0fc5571611a52537a2c5497e34052d1b418dee2be02ecc9")))
    moment = runpy.run_path(str(pin(root/"BKL046-MARS-ZTF-momenti-stellari-20261206"/"misura-momenti.py",
        code["misura-momenti.py"])))
    shape = runpy.run_path(str(pin(root/"BKL046-MARS-ZTF-kernel-empirico-20261206"/"collauda-flusso.py",
        code["collauda-flusso.py"])))
    stars = roster(root,left[2])
    ids = ["20250509371586","20250606328808"]
    result = engine["measure_pair"](ids,left,right,stars,left[2],core,aperture,moment,shape)
    if result["rosterCount"] != len(stars):
        raise ValueError("Roster count changed")
    result.pop("empiricalMoments", None)
    return dict(schema="BKL046_ZTF_TRIFID_CATALOG_CENTRE_PHOTOMETRY_V1", catalogCentreDegrees=CENTRE,
        historicalFieldExposuresExcludingTrueCentre=historical, historicalCentreDistanceDegrees=record["centerDistanceDeg"],
        scienceMaskOffsets=[off1,off2], selection=dict(halfWidthArcsec=450,gaiaG=[14.5,17.5],
        neighbourExclusionArcsec=8, sectorSizeArcsec=225, properMotionJulianEpoch=2025.4, freeze="exploratory fixed before measurement"),
        result=result, nativeExecutions=0, scientificClosure=False)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
